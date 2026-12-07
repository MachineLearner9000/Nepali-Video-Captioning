import { Upload, Sparkles } from "lucide-react";

export default function Hero({ onUploadClick }) {
  return (
    <section className="pt-20 pb-12 px-6">
      <div className="max-w-3xl mx-auto text-center">
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-accent-light border border-accent/10 text-accent text-[13px] font-medium mb-6">
          <Sparkles className="w-3.5 h-3.5" />
          Deep Learning Powered
        </div>

        <h1 className="text-[clamp(32px,5vw,48px)] font-bold tracking-tight leading-[1.1] text-text-primary mb-5">
          Generate Nepali Video
          <br />
          Captions with AI
        </h1>

        <p className="text-[17px] text-text-secondary leading-relaxed max-w-xl mx-auto mb-10">
          Upload a Nepali video and our deep learning model automatically
          generates descriptive captions in real time.
        </p>

        <div className="flex items-center justify-center gap-3">
          <button
            onClick={onUploadClick}
            className="inline-flex items-center gap-2 px-6 py-3 bg-accent text-white text-[15px] font-medium rounded-xl hover:bg-accent-hover active:scale-[0.98] transition-all duration-150 shadow-sm"
          >
            <Upload className="w-4 h-4" />
            Upload Video
          </button>
          <a
            href="#model-info"
            className="inline-flex items-center gap-2 px-6 py-3 bg-white text-text-primary text-[15px] font-medium rounded-xl border border-border hover:border-text-muted hover:shadow-sm active:scale-[0.98] transition-all duration-150"
          >
            Learn More
          </a>
        </div>
      </div>
    </section>
  );
}
