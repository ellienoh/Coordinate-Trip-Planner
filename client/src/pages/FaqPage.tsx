import { useState } from "react";
import { faqEntries } from "@/data/faqEntries";
import { filterFaq, groupByCategory } from "@/utils/faqSearch";
import styles from "./FaqPage.module.css";

export default function FaqPage() {
    const [query, set_query] = useState("");

    const results = filterFaq(faqEntries, query);
    const groups = groupByCategory(results);

    return (
        <div className={styles.page}>
            <h1>FAQ and troubleshooting</h1>
            <p>Find answers to common questions about Coordinate.</p>

            <div className={styles.search_row}>
                <input
                    type="search"
                    className={styles.search_input}
                    placeholder="Search questions and answers"
                    value={query}
                    onChange={e => set_query(e.target.value)}
                    aria-label="Search the FAQ"
                />
                {query && (
                    <button type="button" onClick={() => set_query("")}>
                        Clear
                    </button>
                )}
            </div>

            {results.length === 0 && (
                <p className={styles.empty}>
                    No results were found for "{query.trim()}". Try a different keyword.
                </p>
            )}

            {groups.map(group => (
                <section key={group.category} className={styles.category}>
                    <h2>{group.category}</h2>
                    {group.entries.map(entry => (
                        <details key={entry.id} className={styles.entry}>
                            <summary>{entry.question}</summary>
                            <p>{entry.answer}</p>
                        </details>
                    ))}
                </section>
            ))}
        </div>
    );
}