import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import type { Activity } from "../types/Activity";
import ActivityCard from "./ActivityCard";
import styles from "./SortableActivityCard.module.css";

interface Props {
    activity: Activity;
    can_reorder: boolean;
    can_edit: boolean;
    on_edit?: (id: number) => void;
    on_delete?: (id: number) => void;
}

export default function SortableActivityCard({ activity, can_reorder, can_edit, on_edit, on_delete }: Props) {
    const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
        id: activity.id,
        disabled: !can_reorder,
    });

    const style = {
        transform: CSS.Transform.toString(transform),
        transition,
        opacity: isDragging ? 0.5 : 1,
    };

    return (
        <div ref={setNodeRef} style={style} className={styles.row}>
            {can_reorder && (
                <button className={styles.drag_handle} aria-label="Drag to reorder" {...attributes} {...listeners}>
                    ⠿
                </button>
            )}
            <ActivityCard activity={activity} can_edit={can_edit} on_edit={on_edit} on_delete={on_delete} />
        </div>
    );
}