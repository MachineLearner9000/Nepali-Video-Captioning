import {
  Upload,
  ScanLine,
  Eye,
  Languages,
  CheckCircle,
  Loader,
  Clock,
} from "lucide-react";

const STEPS = [
  { key: "waiting", label: "Waiting for upload", icon: Clock },
  { key: "uploading", label: "Uploading video…", icon: Upload },
  { key: "extracting", label: "Extracting frames…", icon: ScanLine },
  { key: "vision", label: "Running vision model…", icon: Eye },
  { key: "generating", label: "Generating captions…", icon: Languages },
  { key: "complete", label: "Complete", icon: CheckCircle },
];

export default function StatusCard({ status, progress }) {
  const currentIdx = STEPS.findIndex((s) => s.key === status);
  const isComplete = status === "complete";
  const isWaiting = status === "waiting";

  return (
    <section className="px-6 pb-8">
      <div className="max-w-3xl mx-auto">
        <div className="bg-white rounded-2xl border border-border shadow-sm p-6">
          {/* Header row */}
          <div className="flex items-center justify-between mb-5">
            <h3 className="text-[15px] font-semibold text-text-primary">
              Processing Status
            </h3>
            {!isWaiting && (
              <span
                className={`text-[12px] font-medium px-2.5 py-1 rounded-full ${
                  isComplete
                    ? "bg-emerald-50 text-emerald-600"
                    : "bg-accent-light text-accent"
                }`}
              >
                {isComplete ? "Done" : "Processing"}
              </span>
            )}
          </div>

          {/* Steps */}
          <div className="space-y-0">
            {STEPS.map((step, idx) => {
              const Icon = step.icon;
              const isActive = idx === currentIdx;
              const isDone = idx < currentIdx;

              if (isWaiting && idx > 0) return null;

              return (
                <div
                  key={step.key}
                  className={`flex items-center gap-3 py-2.5 px-3 rounded-lg transition-colors duration-200 ${
                    isActive ? "bg-border-light/70" : ""
                  }`}
                >
                  <div
                    className={`w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors duration-200 ${
                      isDone
                        ? "bg-emerald-50 text-emerald-500"
                        : isActive
                        ? "bg-accent-light text-accent"
                        : "bg-border-light text-text-muted"
                    }`}
                  >
                    {isActive && !isComplete ? (
                      <Loader className="w-3.5 h-3.5 animate-spin" />
                    ) : isDone || (isActive && isComplete) ? (
                      <CheckCircle className="w-3.5 h-3.5" />
                    ) : (
                      <Icon className="w-3.5 h-3.5" />
                    )}
                  </div>
                  <span
                    className={`text-[14px] ${
                      isDone
                        ? "text-text-muted line-through"
                        : isActive
                        ? "text-text-primary font-medium"
                        : "text-text-muted"
                    }`}
                  >
                    {step.label}
                  </span>
                </div>
              );
            })}
          </div>

          {/* Progress bar */}
          {!isWaiting && (
            <div className="mt-5">
              <div className="flex items-center justify-between text-[12px] text-text-muted mb-2">
                <span>Progress</span>
                <span>{Math.round(progress)}%</span>
              </div>
              <div className="w-full h-1.5 bg-border-light rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-500 ease-out ${
                    isComplete ? "bg-emerald-500" : "bg-accent"
                  }`}
                  style={{ width: `${progress}%` }}
                />
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
