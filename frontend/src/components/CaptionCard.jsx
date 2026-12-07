export default function CaptionCard({ timestamp, text, index }) {
  return (
    <div
      className={`caption-fade-in flex gap-4 p-4 rounded-xl transition-all duration-150 hover:shadow-sm ${
        index % 2 === 0 ? "bg-white" : "bg-border-light/40"
      }`}
      style={{ animationDelay: `${index * 60}ms` }}
    >
      <span className="shrink-0 inline-flex items-center justify-center h-7 px-2.5 rounded-md bg-accent-light text-accent text-[12px] font-mono font-semibold tabular-nums">
        {timestamp}
      </span>
      <p className="text-[15px] text-text-primary leading-relaxed pt-0.5">
        {text}
      </p>
    </div>
  );
}
