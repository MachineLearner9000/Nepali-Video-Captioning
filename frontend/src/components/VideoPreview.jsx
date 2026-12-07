import { FileVideo, X, Clock, Monitor, HardDrive } from "lucide-react";

export default function VideoPreview({ file, onRemove }) {
  const url = URL.createObjectURL(file);
  const sizeMB = (file.size / (1024 * 1024)).toFixed(1);

  return (
    <div className="space-y-4">
      <div className="relative rounded-xl overflow-hidden bg-black aspect-video">
        <video
          src={url}
          controls
          className="w-full h-full object-contain"
          aria-label="Uploaded video preview"
        />
      </div>

      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4 text-[13px] text-text-secondary">
          <span className="inline-flex items-center gap-1.5">
            <FileVideo className="w-3.5 h-3.5" />
            {file.name}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <HardDrive className="w-3.5 h-3.5" />
            {sizeMB} MB
          </span>
        </div>

        <button
          onClick={onRemove}
          aria-label="Remove video"
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-[13px] text-red-500 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors duration-150"
        >
          <X className="w-3.5 h-3.5" />
          Remove
        </button>
      </div>
    </div>
  );
}
