interface Props {
  on_fill: () => void;
}

export default function DemoFillButton({ on_fill }: Props) {
  if (!import.meta.env.DEV && import.meta.env.VITE_ENABLE_DEMO_FILL !== "true") return null;
  return (
    <button
      type="button"   // so it doesn't submit the form
      onClick={on_fill}
      style={{
        alignSelf: "flex-end",
        padding: "4px 10px",
        border: "1px dashed #999",
        borderRadius: 6,
        background: "transparent",
        color: "#666",
        fontSize: 13,
        cursor: "pointer",
      }}
    >
      Fill demo data
    </button>
  );
}