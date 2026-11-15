import { useEffect, useState } from 'react'
import { useParams } from 'react-router'
import { API_BASE } from '@/config'
import ConfirmDeleteModal from '@/components/ConfirmDeleteModal'

const CATEGORIES = [
    'Transportation',
    'Accommodation',
    'Food & Dining',
    'Activities & Entertainment',
    'Shopping',
    'Fees & Tickets',
    'Other',
] as const

function is_predefined(category: string): boolean {
    return (CATEGORIES as readonly string[]).slice(0, -1).includes(category)
}

function get_effective_category(sel: string, custom: string): string {
    return sel === 'Other' ? custom.trim() : sel
}

type TripInfo = {
    id: number
    title: string
    start_date: string
    end_date: string
    budget: string | null
    is_owner: boolean
    can_edit: boolean
}

type Expense = {
    id: number
    name: string
    category: string
    amount: string
    created_by_username: string
    created_at: string
}

type Summary = {
    total: string
    budget: string | null
    remaining: string | null
    is_over_budget: boolean
}

function parse_expense_response(data: Record<string, unknown>): { expense: Expense; summary: Summary } {
    return {
        expense: data.expense as Expense,
        summary: {
            total: data.total as string,
            budget: data.budget as string | null,
            remaining: data.remaining as string | null,
            is_over_budget: data.is_over_budget as boolean,
        },
    }
}

export default function ExpensesPage() {
    const { trip_id } = useParams()

    const [loading, set_loading] = useState(true)
    const [error, set_error] = useState('')
    const [trip, set_trip] = useState<TripInfo | null>(null)
    const [expenses, set_expenses] = useState<Expense[]>([])
    const [summary, set_summary] = useState<Summary | null>(null)

    // Add form state
    const [add_name, set_add_name] = useState('')
    const [add_cat_sel, set_add_cat_sel] = useState('')
    const [add_cat_custom, set_add_cat_custom] = useState('')
    const [add_amount, set_add_amount] = useState('')
    const [add_error, set_add_error] = useState('')
    const [add_busy, set_add_busy] = useState(false)

    // Inline edit state
    const [editing_id, set_editing_id] = useState<number | null>(null)
    const [edit_name, set_edit_name] = useState('')
    const [edit_cat_sel, set_edit_cat_sel] = useState('')
    const [edit_cat_custom, set_edit_cat_custom] = useState('')
    const [edit_amount, set_edit_amount] = useState('')
    const [edit_error, set_edit_error] = useState('')
    const [edit_busy, set_edit_busy] = useState(false)

    // Delete state
    const [delete_id, set_delete_id] = useState<number | null>(null)
    const [delete_busy, set_delete_busy] = useState(false)

    // Budget edit state
    const [budget_editing, set_budget_editing] = useState(false)
    const [budget_value, set_budget_value] = useState('')
    const [budget_error, set_budget_error] = useState('')
    const [budget_busy, set_budget_busy] = useState(false)

    useEffect(() => {
        let cancelled = false

        async function load() {
            set_loading(true)
            set_error('')
            try {
                const [trip_res, exp_res] = await Promise.all([
                    fetch(`${API_BASE}/api/trips/${trip_id}`, { credentials: 'include' }),
                    fetch(`${API_BASE}/api/trips/${trip_id}/expenses`, { credentials: 'include' }),
                ])

                if (trip_res.status === 401 || exp_res.status === 401) {
                    throw new Error('Please log in to view expenses.')
                }
                if (trip_res.status === 403 || exp_res.status === 403) {
                    throw new Error("You don't have access to this trip's expenses.")
                }
                if (!trip_res.ok) throw new Error('Failed to load trip.')
                if (!exp_res.ok) throw new Error('Failed to load expenses.')

                const trip_data: TripInfo = await trip_res.json()
                const exp_data = await exp_res.json() as {
                    expenses: Expense[]
                    total: string
                    budget: string | null
                    remaining: string | null
                    is_over_budget: boolean
                }

                if (cancelled) return

                set_trip(trip_data)
                set_expenses(exp_data.expenses)
                set_summary({
                    total: exp_data.total,
                    budget: exp_data.budget,
                    remaining: exp_data.remaining,
                    is_over_budget: exp_data.is_over_budget,
                })
            } catch (err) {
                if (!cancelled) {
                    set_error(err instanceof Error ? err.message : 'Something went wrong.')
                }
            } finally {
                if (!cancelled) set_loading(false)
            }
        }

        load()
        return () => { cancelled = true }
    }, [trip_id])

    async function handle_add(e: React.FormEvent) {
        e.preventDefault()
        const name = add_name.trim()
        const amount = add_amount.trim()
        if (!name) { set_add_error('Name is required.'); return }
        if (!add_cat_sel) { set_add_error('Please select a category.'); return }
        if (add_cat_sel === 'Other' && !add_cat_custom.trim()) {
            set_add_error('Please enter a custom category.')
            return
        }
        const category = get_effective_category(add_cat_sel, add_cat_custom)
        if (!amount) { set_add_error('Amount is required.'); return }

        set_add_busy(true)
        set_add_error('')
        try {
            const res = await fetch(`${API_BASE}/api/trips/${trip_id}/expenses`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'include',
                body: JSON.stringify({ name, category, amount }),
            })
            const data = await res.json() as Record<string, unknown>
            if (!res.ok) {
                set_add_error((data.error as string) || 'Failed to add expense.')
                return
            }
            const { expense, summary: new_summary } = parse_expense_response(data)
            set_expenses(prev => [...prev, expense])
            set_summary(new_summary)
            set_add_name('')
            set_add_cat_sel('')
            set_add_cat_custom('')
            set_add_amount('')
        } catch {
            set_add_error('Network error. Please try again.')
        } finally {
            set_add_busy(false)
        }
    }

    function start_edit(expense: Expense) {
        set_editing_id(expense.id)
        set_edit_name(expense.name)
        set_edit_cat_sel(is_predefined(expense.category) ? expense.category : 'Other')
        set_edit_cat_custom(is_predefined(expense.category) ? '' : expense.category)
        set_edit_amount(expense.amount)
        set_edit_error('')
    }

    function cancel_edit() {
        set_editing_id(null)
        set_edit_error('')
    }

    async function handle_edit_save(expense_id: number) {
        const name = edit_name.trim()
        const amount = edit_amount.trim()
        if (!name) { set_edit_error('Name cannot be empty.'); return }
        if (!edit_cat_sel) { set_edit_error('Please select a category.'); return }
        if (edit_cat_sel === 'Other' && !edit_cat_custom.trim()) {
            set_edit_error('Please enter a custom category.')
            return
        }
        const category = get_effective_category(edit_cat_sel, edit_cat_custom)
        if (!amount) { set_edit_error('Amount cannot be empty.'); return }

        set_edit_busy(true)
        set_edit_error('')
        try {
            const res = await fetch(
                `${API_BASE}/api/trips/${trip_id}/expenses/${expense_id}`,
                {
                    method: 'PATCH',
                    headers: { 'Content-Type': 'application/json' },
                    credentials: 'include',
                    body: JSON.stringify({ name, category, amount }),
                }
            )
            const data = await res.json() as Record<string, unknown>
            if (!res.ok) {
                set_edit_error((data.error as string) || 'Failed to update expense.')
                return
            }
            const { expense, summary: new_summary } = parse_expense_response(data)
            set_expenses(prev => prev.map(e => e.id === expense_id ? expense : e))
            set_summary(new_summary)
            set_editing_id(null)
        } catch {
            set_edit_error('Network error. Please try again.')
        } finally {
            set_edit_busy(false)
        }
    }

    async function handle_delete_confirm() {
        if (delete_id === null) return
        set_delete_busy(true)
        try {
            const res = await fetch(
                `${API_BASE}/api/trips/${trip_id}/expenses/${delete_id}`,
                { method: 'DELETE', credentials: 'include' }
            )
            const data = await res.json() as Record<string, unknown>
            if (!res.ok) {
                set_error((data.error as string) || 'Failed to delete expense.')
                set_delete_id(null)
                return
            }
            set_expenses(prev => prev.filter(e => e.id !== delete_id))
            set_summary({
                total: data.total as string,
                budget: data.budget as string | null,
                remaining: data.remaining as string | null,
                is_over_budget: data.is_over_budget as boolean,
            })
            set_delete_id(null)
        } catch {
            set_error('Network error. Please try again.')
            set_delete_id(null)
        } finally {
            set_delete_busy(false)
        }
    }

    async function handle_budget_save(e: React.FormEvent) {
        e.preventDefault()
        if (!trip) return

        const raw = budget_value.trim()
        if (raw !== '') {
            const num = parseFloat(raw)
            if (isNaN(num) || num <= 0) {
                set_budget_error('Budget must be a positive number.')
                return
            }
        }

        set_budget_busy(true)
        set_budget_error('')
        try {
            const res = await fetch(`${API_BASE}/api/trips/${trip_id}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'include',
                body: JSON.stringify({
                    title: trip.title,
                    start_date: trip.start_date,
                    end_date: trip.end_date,
                    budget: raw || null,
                }),
            })
            const data = await res.json() as Record<string, unknown>
            if (!res.ok) {
                set_budget_error((data.error as string) || 'Failed to update budget.')
                return
            }
            const new_budget = (data.budget as string | null) ?? null
            set_trip(prev => prev ? { ...prev, budget: new_budget } : prev)

            const exp_res = await fetch(
                `${API_BASE}/api/trips/${trip_id}/expenses`,
                { credentials: 'include' }
            )
            if (exp_res.ok) {
                const exp_data = await exp_res.json() as {
                    total: string
                    budget: string | null
                    remaining: string | null
                    is_over_budget: boolean
                }
                set_summary({
                    total: exp_data.total,
                    budget: exp_data.budget,
                    remaining: exp_data.remaining,
                    is_over_budget: exp_data.is_over_budget,
                })
            }

            set_budget_editing(false)
        } catch {
            set_budget_error('Network error. Please try again.')
        } finally {
            set_budget_busy(false)
        }
    }

    if (loading) return <p className="loading">Loading…</p>
    if (error) return <p className="error">{error}</p>

    const can_edit = trip?.can_edit ?? false
    const is_owner = trip?.is_owner ?? false

    return (
        <div className="expenses-page">
            <section className="expenses-summary-section">
                <div className="expenses-summary-header">
                    <h2>Budget &amp; Expenses</h2>
                    {is_owner && !budget_editing && (
                        <button
                            className="expenses-edit-budget-button"
                            type="button"
                            onClick={() => {
                                set_budget_value(trip?.budget ?? '')
                                set_budget_editing(true)
                                set_budget_error('')
                            }}
                        >
                            {trip?.budget ? 'Edit Budget' : 'Set Budget'}
                        </button>
                    )}
                </div>

                {budget_editing && (
                    <form
                        className="expenses-budget-form"
                        onSubmit={handle_budget_save}
                        noValidate
                    >
                        <label className="expenses-field-label" htmlFor="budget-input">
                            Budget ($) — leave blank to clear
                        </label>
                        <div className="expenses-budget-row">
                            <input
                                id="budget-input"
                                type="number"
                                step="0.01"
                                min="0.01"
                                className="expenses-input"
                                value={budget_value}
                                onChange={e => set_budget_value(e.target.value)}
                                disabled={budget_busy}
                                placeholder="e.g. 1500.00"
                            />
                            <button
                                type="submit"
                                className="expenses-save-button"
                                disabled={budget_busy}
                            >
                                {budget_busy ? 'Saving…' : 'Save'}
                            </button>
                            <button
                                type="button"
                                className="expenses-cancel-button"
                                disabled={budget_busy}
                                onClick={() => { set_budget_editing(false); set_budget_error('') }}
                            >
                                Cancel
                            </button>
                        </div>
                        {budget_error && (
                            <p className="error expenses-form-error">{budget_error}</p>
                        )}
                    </form>
                )}

                {summary && (
                    <div className="expenses-summary-grid">
                        <div className="expenses-summary-item">
                            <span className="expenses-summary-label">Total Spent</span>
                            <span className="expenses-summary-value">${summary.total}</span>
                        </div>
                        {summary.budget !== null && (
                            <>
                                <div className="expenses-summary-item">
                                    <span className="expenses-summary-label">Budget</span>
                                    <span className="expenses-summary-value">${summary.budget}</span>
                                </div>
                                <div className="expenses-summary-item">
                                    <span className="expenses-summary-label">Remaining</span>
                                    <span
                                        className={
                                            'expenses-summary-value' +
                                            (summary.is_over_budget ? ' expenses-over-budget-value' : '')
                                        }
                                    >
                                        ${summary.remaining}
                                    </span>
                                </div>
                            </>
                        )}
                        {summary.budget === null && (
                            <p className="expenses-no-budget">
                                {is_owner
                                    ? 'No budget set. Use "Set Budget" above to add one.'
                                    : 'No budget set for this trip.'}
                            </p>
                        )}
                    </div>
                )}

                {summary?.is_over_budget && (
                    <p className="expenses-over-budget-warning" role="alert">
                        This trip is over budget.
                    </p>
                )}
            </section>

            {can_edit && (
                <section className="expenses-add-section">
                    <h2>Add Expense</h2>
                    <form
                        className="expenses-add-form"
                        onSubmit={handle_add}
                        noValidate
                    >
                        <div className="expenses-form-row">
                            <div className="expenses-field">
                                <label className="expenses-field-label" htmlFor="add-name">
                                    Name
                                </label>
                                <input
                                    id="add-name"
                                    type="text"
                                    className="expenses-input"
                                    value={add_name}
                                    onChange={e => set_add_name(e.target.value)}
                                    disabled={add_busy}
                                    placeholder="e.g. Hotel"
                                />
                            </div>
                            <div className="expenses-field">
                                <label className="expenses-field-label" htmlFor="add-category">
                                    Category
                                </label>
                                <select
                                    id="add-category"
                                    className="expenses-input"
                                    value={add_cat_sel}
                                    onChange={e => {
                                        set_add_cat_sel(e.target.value)
                                        if (e.target.value !== 'Other') set_add_cat_custom('')
                                    }}
                                    disabled={add_busy}
                                >
                                    <option value="" disabled>Select a category</option>
                                    {CATEGORIES.map(c => (
                                        <option key={c} value={c}>{c}</option>
                                    ))}
                                </select>
                                {add_cat_sel === 'Other' && (
                                    <div className="expenses-custom-category">
                                        <label
                                            className="expenses-field-label"
                                            htmlFor="add-cat-custom"
                                        >
                                            Custom Category
                                        </label>
                                        <input
                                            id="add-cat-custom"
                                            type="text"
                                            className="expenses-input"
                                            value={add_cat_custom}
                                            onChange={e => set_add_cat_custom(e.target.value)}
                                            disabled={add_busy}
                                            placeholder="e.g. Souvenirs"
                                        />
                                    </div>
                                )}
                            </div>
                            <div className="expenses-field">
                                <label className="expenses-field-label" htmlFor="add-amount">
                                    Amount ($)
                                </label>
                                <input
                                    id="add-amount"
                                    type="number"
                                    step="0.01"
                                    min="0.01"
                                    className="expenses-input"
                                    value={add_amount}
                                    onChange={e => set_add_amount(e.target.value)}
                                    disabled={add_busy}
                                    placeholder="0.00"
                                />
                            </div>
                        </div>
                        {add_error && (
                            <p className="error expenses-form-error">{add_error}</p>
                        )}
                        <button
                            type="submit"
                            className="expenses-add-button"
                            disabled={add_busy}
                        >
                            {add_busy ? 'Adding…' : 'Add Expense'}
                        </button>
                    </form>
                </section>
            )}

            <section className="expenses-list-section">
                <h2>Expenses</h2>
                {expenses.length === 0 ? (
                    <p className="expenses-empty">No expenses recorded yet.</p>
                ) : (
                    <ul className="expenses-list">
                        {expenses.map(expense => (
                            <li key={expense.id} className="expenses-list-item">
                                {editing_id === expense.id ? (
                                    <div className="expenses-edit-form">
                                        <div className="expenses-form-row">
                                            <div className="expenses-field">
                                                <label
                                                    className="expenses-field-label"
                                                    htmlFor={`edit-name-${expense.id}`}
                                                >
                                                    Name
                                                </label>
                                                <input
                                                    id={`edit-name-${expense.id}`}
                                                    type="text"
                                                    className="expenses-input"
                                                    value={edit_name}
                                                    onChange={e => set_edit_name(e.target.value)}
                                                    disabled={edit_busy}
                                                />
                                            </div>
                                            <div className="expenses-field">
                                                <label
                                                    className="expenses-field-label"
                                                    htmlFor={`edit-category-${expense.id}`}
                                                >
                                                    Category
                                                </label>
                                                <select
                                                    id={`edit-category-${expense.id}`}
                                                    className="expenses-input"
                                                    value={edit_cat_sel}
                                                    onChange={e => {
                                                        set_edit_cat_sel(e.target.value)
                                                        if (e.target.value !== 'Other') set_edit_cat_custom('')
                                                    }}
                                                    disabled={edit_busy}
                                                >
                                                    <option value="" disabled>Select a category</option>
                                                    {CATEGORIES.map(c => (
                                                        <option key={c} value={c}>{c}</option>
                                                    ))}
                                                </select>
                                                {edit_cat_sel === 'Other' && (
                                                    <div className="expenses-custom-category">
                                                        <label
                                                            className="expenses-field-label"
                                                            htmlFor={`edit-cat-custom-${expense.id}`}
                                                        >
                                                            Custom Category
                                                        </label>
                                                        <input
                                                            id={`edit-cat-custom-${expense.id}`}
                                                            type="text"
                                                            className="expenses-input"
                                                            value={edit_cat_custom}
                                                            onChange={e => set_edit_cat_custom(e.target.value)}
                                                            disabled={edit_busy}
                                                            placeholder="e.g. Souvenirs"
                                                        />
                                                    </div>
                                                )}
                                            </div>
                                            <div className="expenses-field">
                                                <label
                                                    className="expenses-field-label"
                                                    htmlFor={`edit-amount-${expense.id}`}
                                                >
                                                    Amount ($)
                                                </label>
                                                <input
                                                    id={`edit-amount-${expense.id}`}
                                                    type="number"
                                                    step="0.01"
                                                    min="0.01"
                                                    className="expenses-input"
                                                    value={edit_amount}
                                                    onChange={e => set_edit_amount(e.target.value)}
                                                    disabled={edit_busy}
                                                />
                                            </div>
                                        </div>
                                        {edit_error && (
                                            <p className="error expenses-form-error">{edit_error}</p>
                                        )}
                                        <div className="expenses-edit-actions">
                                            <button
                                                type="button"
                                                className="expenses-save-button"
                                                onClick={() => handle_edit_save(expense.id)}
                                                disabled={edit_busy}
                                            >
                                                {edit_busy ? 'Saving…' : 'Save'}
                                            </button>
                                            <button
                                                type="button"
                                                className="expenses-cancel-button"
                                                onClick={cancel_edit}
                                                disabled={edit_busy}
                                            >
                                                Cancel
                                            </button>
                                        </div>
                                    </div>
                                ) : (
                                    <div className="expenses-item-content">
                                        <div className="expenses-item-info">
                                            <span className="expenses-item-name">{expense.name}</span>
                                            <span className="expenses-item-category">
                                                {expense.category}
                                            </span>
                                            <span className="expenses-item-meta">
                                                added by {expense.created_by_username}
                                            </span>
                                        </div>
                                        <div className="expenses-item-right">
                                            <span className="expenses-item-amount">
                                                ${expense.amount}
                                            </span>
                                            {can_edit && (
                                                <div className="expenses-item-actions">
                                                    <button
                                                        type="button"
                                                        className="expenses-action-button"
                                                        onClick={() => start_edit(expense)}
                                                        aria-label={`Edit ${expense.name}`}
                                                    >
                                                        Edit
                                                    </button>
                                                    <button
                                                        type="button"
                                                        className="expenses-action-button expenses-delete-action"
                                                        onClick={() => set_delete_id(expense.id)}
                                                        aria-label={`Delete ${expense.name}`}
                                                    >
                                                        Delete
                                                    </button>
                                                </div>
                                            )}
                                        </div>
                                    </div>
                                )}
                            </li>
                        ))}
                    </ul>
                )}
            </section>

            <ConfirmDeleteModal
                will_delete={delete_id !== null}
                object="expense"
                saving={delete_busy}
                on_no={() => set_delete_id(null)}
                on_yes={handle_delete_confirm}
            />
        </div>
    )
}
