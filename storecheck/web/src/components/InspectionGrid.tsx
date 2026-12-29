import InspectionCard from "./InspectionCard";
import type { InspectionItem } from "../types";

interface Props {
  items: InspectionItem[];
  fieldNames: string[];
  onOpen: (item: InspectionItem) => void;
}

export default function InspectionGrid({ items, fieldNames, onOpen }: Props) {
  return (
    <section
      className="record-board"
      data-testid="record-board"
      aria-label="巡检记录"
    >
      {items.map((item) => (
        <InspectionCard
          key={item.id}
          inspection={item}
          fieldNames={fieldNames}
          onOpen={onOpen}
        />
      ))}
    </section>
  );
}
