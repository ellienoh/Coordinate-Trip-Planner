export interface FaqEntry {
    id: string;
    category: string;
    question: string;
    answer: string;
}

export interface FaqGroup {
    category: string;
    entries: FaqEntry[];
}