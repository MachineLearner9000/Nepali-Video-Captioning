import { useRef, useState, useCallback } from "react";
import { Upload, FileVideo } from "lucide-react";
import VideoPreview from "./VideoPreview";

const ACCEPTED_TYPES = ["video/mp4", "video/quicktime", "video/x-msvideo", "video/webm"];
const MAX_SIZE_MB = 500;

export default function UploadCard({ file, onFileSelect, onFileRemove, uploadRef }) {
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleFile = useCallback(
    (f) => {
      if (!ACCEPTED_TYPES.includes(f.type)) {
        alert("Unsupported file format. Please upload MP4, MOV, AVI, or WebM.");
        return;
      }
      if (f.size > MAX_SIZE_MB * 1024 * 1024) {
        alert(`File is too large. Maximum size is ${MAX_SIZE_MB}MB.`);
        return;
      }
      onFileSelect(f);
    },
    [onFileSelect]
  );

  const handleDrop = useCallback(
    (e) => {
      e.preventDefault();
      setIsDragging(false);
      const f = e.dataTransfer.files?.[0];
      if (f) handleFile(f);
    },
    [handleFile]
  );

  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const handleInputChange = useCallback(
    (e) => {
      const f = e.target.files?.[0];
      if (f) handleFile(f);
    },
    [handleFile]
  );

  return (
    <section ref={uploadRef} className="px-6 pb-8">
      <div className="max-w-3xl mx-auto">
        <div className="bg-white rounded-2xl border border-border shadow-sm p-8">
          {file ? (
            <VideoPreview file={file} onRemove={onFileRemove} />
          ) : (
            <>
              <div className="text-center mb-6">
                <h2 className="text-xl font-semibold text-text-primary mb-1">
                  Upload Your Video
                </h2>
                <p className="text-[14px] text-text-secondary">
                  Drag & drop your video file or click to browse
                </p>
              </div>

              <div
                onDrop={handleDrop}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onClick={() => inputRef.current?.click()}
                role="button"
                tabIndex={0}
                aria-label="Upload video file"
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") inputRef.current?.click();
                }}
                className={`
                  relative cursor-pointer rounded-xl border-2 border-dashed p-12
                  flex flex-col items-center justify-center gap-4
                  transition-all duration-200
                  ${
                    isDragging
                      ? "border-accent bg-accent-light scale-[1.01]"
                      : "border-border hover:border-text-muted hover:bg-border-light/50"
                  }
                `}
              >
                <div
                  className={`w-14 h-14 rounded-2xl flex items-center justify-center transition-colors duration-200 ${
                    isDragging ? "bg-accent/10" : "bg-border-light"
                  }`}
                >
                  {isDragging ? (
                    <FileVideo className="w-6 h-6 text-accent" />
                  ) : (
                    <Upload className="w-6 h-6 text-text-muted" />
                  )}
                </div>

                <div className="text-center">
                  <p className="text-[15px] font-medium text-text-primary mb-1">
                    {isDragging ? "Drop your video here" : "Click to upload or drag & drop"}
                  </p>
                  <p className="text-[13px] text-text-muted">
                    MP4, MOV, AVI, WebM — up to {MAX_SIZE_MB}MB
                  </p>
                </div>

                <input
                  ref={inputRef}
                  type="file"
                  accept="video/*"
                  onChange={handleInputChange}
                  className="hidden"
                  aria-hidden="true"
                />
              </div>
            </>
          )}
        </div>
      </div>
    </section>
  );
}
