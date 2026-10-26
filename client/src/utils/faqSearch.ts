import type { FaqEntry, FaqGroup } from "@/types/Faq";

// Keep only the entries whose question or answer contains the search text.
// An empty search returns every entry.
export function filterFaq(entries: FaqEntry[], query: string): FaqEntry[] {
    const search = query.trim().toLowerCase();
    if (!search) return entries;

    return entries.filter(
        entry =>
            entry.question.toLowerCase().includes(search) ||
            entry.answer.toLowerCase().includes(search),
    );
}

// Group entries by category, keeping the order the categories first appear in.
export function groupByCategory(entries: FaqEntry[]): FaqGroup[] {
    const groups: FaqGroup[] = [];
    for (const entry of entries) {
        let group = groups.find(g => g.category === entry.category);
        if (!group) {
            group = { category: entry.category, entries: [] };
            groups.push(group);
        }
        group.entries.push(entry);
    }
    return groups;
}