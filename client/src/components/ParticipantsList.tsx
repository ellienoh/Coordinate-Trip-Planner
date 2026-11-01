import styles from "./ParticipantsList.module.css"

export type Participant = {
    id: number
    username: string
    can_edit: boolean
}

type Props = {
    owner_username: string
    participants: Participant[]
    is_owner: boolean
    pending_usernames?: Set<string>
    on_remove: (username: string) => void
    on_toggle_edit: (username: string, can_edit: boolean) => void
}

export default function ParticipantsList({
    owner_username,
    participants,
    is_owner,
    pending_usernames = new Set(),
    on_remove,
    on_toggle_edit,
}: Props) {
    return (
        <ul className={styles.list}>
            <li className={styles.item}>
                <span>{owner_username}</span>
                <span className={styles.badge}>Owner</span>
            </li>
            {participants.map(p => (
                <li key={p.id} className={styles.item}>
                    <span>{p.username}</span>
                    {is_owner ? (
                        <div className={styles.actions}>
                            <label className={styles.toggle}>
                                <input
                                    type="checkbox"
                                    role="switch"
                                    checked={p.can_edit}
                                    disabled={pending_usernames.has(p.username)}
                                    onChange={e => on_toggle_edit(p.username, e.target.checked)}
                                />
                                <span className={styles.track} aria-hidden="true" />
                                <span>Can edit</span>
                            </label>
                            <button
                                className={styles.remove}
                                onClick={() => on_remove(p.username)}
                                aria-label={`Remove ${p.username} from trip`}
                            >
                                Remove
                            </button>
                        </div>
                    ) : (
                        p.can_edit && <span className={styles.badge}>Editor</span>
                    )}
                </li>
            ))}
        </ul>
    )
}