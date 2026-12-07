import { useRef, useEffect } from "react";
import Navbar from "./components/Navbar";
import Hero from "./components/Hero";
import UploadCard from "./components/UploadCard";
import StatusCard from "./components/StatusCard";
import CaptionList from "./components/CaptionList";
import Footer from "./components/Footer";
import useCaptionPipeline from "./hooks/useCaptionPipeline";

export default function App() {
  const uploadRef = useRef(null);
  const autoStartRef = useRef(false);

  const {
    file,
    status,
    progress,
    captions,
    isGenerating,
    handleFileSelect,
    handleFileRemove,
    startProcessing,
  } = useCaptionPipeline();

  const scrollToUpload = () => {
    uploadRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  // Only auto-start if video is present
  useEffect(() => {
    if (file && autoStartRef.current) {
      autoStartRef.current = false;
      startProcessing();
    }
  }, [file, startProcessing]);

  return (
    <div className="min-h-screen flex flex-col bg-bg">
      <Navbar />

      <main className="flex-1">
        <Hero onUploadClick={scrollToUpload} />

        <div className="space-y-6">
          <UploadCard
            file={file}
            onFileSelect={(f) => {
              autoStartRef.current = true;
              handleFileSelect(f);
            }}
            onFileRemove={handleFileRemove}
            uploadRef={uploadRef}
          />
        </div>

        {status !== "waiting" && (
          <StatusCard status={status} progress={progress} />
        )}

        {(captions.length > 0 || isGenerating) && (
          <CaptionList captions={captions} isGenerating={isGenerating} />
        )}
      </main>

      <Footer />
    </div>
  );
}
