import {
    DndContext, closestCenter, KeyboardSensor, PointerSensor,
    useSensor, useSensors, type DragEndEvent,
} from "@dnd-kit/core";
import {
    SortableContext, arrayMove, sortableKeyboardCoordinates, verticalListSortingStrategy,
} from "@dnd-kit/sortable";
import type { Activity } from "../types/Activity";
import SortableActivityCard from "./SortableActivityCard";

interface Props {
    date: string;
    activities: Activity[];          // this day's activities, already in position order
    can_reorder: boolean;
    can_edit: boolean;
    on_reorder: (date: string, ordered_ids: number[]) => void;
    on_edit?: (id: number) => void;
    on_delete?: (id: number) => void;
}

export default function DayActivityList({
    date,
    activities,
    can_reorder,
    can_edit,
    on_reorder,
    on_edit,
    on_delete,
}: Props) {
    const sensors = useSensors(
        useSensor(PointerSensor),
        useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
    );

    const ids = activities.map(a => a.id);

    const handle_drag_end = (event: DragEndEvent) => {
        const { active, over } = event;
        if (!over || active.id === over.id) return;
        const old_index = ids.indexOf(Number(active.id));
        const new_index = ids.indexOf(Number(over.id));
        on_reorder(date, arrayMove(ids, old_index, new_index));
    };

    return (
        <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handle_drag_end}>
            <SortableContext items={ids} strategy={verticalListSortingStrategy}>
                {activities.map(activity => (
                    <SortableActivityCard
                        key={activity.id}
                        activity={activity}
                        can_reorder={can_reorder}
                        can_edit={can_edit}
                        on_edit={on_edit}
                        on_delete={on_delete}
                    />
                ))}
            </SortableContext>
        </DndContext>
    );
}