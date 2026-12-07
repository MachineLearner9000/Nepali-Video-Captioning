import { useRef, useEffect } from "react";
import { MessageSquareText, Loader, Download } from "lucide-react";
import CaptionCard from "./CaptionCard";

export default function CaptionList({ captions, isGenerating }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [captions.length]);

  const handleDownload = () => {
    if (captions.length === 0) return;
    const content = captions.map(c => `[${c.timestamp}] ${c.text}`).join("\n");
    const blob = new Blob([content], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "nepali_captions.txt";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <section className="px-6 pb-8">
      <div className="max-w-3xl mx-auto">
        <div className="bg-white rounded-2xl border border-border shadow-sm overflow-hidden">
          {/* Header */}
          <div className="px-8 pt-6 pb-4 border-b border-border-light">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-semibold text-text-primary flex items-center gap-2">
                  <MessageSquareText className="w-5 h-5 text-accent" />
                  Generated Captions
                </h2>
                <p className="text-[13px] text-text-secondary mt-0.5">
                  AI-generated descriptions appear below during processing
                </p>
              </div>
              {captions.length > 0 && !isGenerating && (
                <button
                  onClick={handleDownload}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-[13px] font-medium text-white bg-accent rounded-lg hover:bg-accent-dark transition-colors"
                >
                  <Download className="w-4 h-4" />
                  Download
                </button>
              )}
            </div>
          </div>

          {/* Caption content */}
          <div className="max-h-[420px] overflow-y-auto px-4 py-3">
            {captions.length === 0 && !isGenerating ? (
              <div className="py-16 text-center">
                <div className="w-12 h-12 bg-border-light rounded-2xl flex items-center justify-center mx-auto mb-4">
                  <MessageSquareText className="w-5 h-5 text-text-muted" />
                </div>
                <p className="text-[14px] text-text-muted">
                  Captions will appear here once processing begins
                </p>
              </div>
            ) : (
              <div className="space-y-1">
                {captions.map((cap, idx) => (
                  <CaptionCard
                    key={idx}
                    timestamp={cap.timestamp}
                    text={cap.text}
                    index={idx}
                  />
                ))}

                {/* Loading indicator */}
                {isGenerating && (
                  <div className="flex items-center gap-3 p-4 caption-fade-in">
                    <Loader className="w-4 h-4 text-accent animate-spin" />
                    <div className="flex gap-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-accent pulse-dot" />
                      <span
                        className="w-1.5 h-1.5 rounded-full bg-accent pulse-dot"
                        style={{ animationDelay: "0.2s" }}
                      />
                      <span
                        className="w-1.5 h-1.5 rounded-full bg-accent pulse-dot"
                        style={{ animationDelay: "0.4s" }}
                      />
                    </div>
                    <span className="text-[13px] text-text-muted">
                      Generating next caption…
                    </span>
                  </div>
                )}
                <div ref={bottomRef} />
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
