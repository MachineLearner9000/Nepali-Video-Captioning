import { useState, useCallback, useRef } from "react";
import { uploadVideo, streamCaptions } from "../services/api";

/**
 * Custom hook that orchestrates the entire upload → process → caption flow.
 */
export default function useCaptionPipeline() {
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState("waiting");
  const [progress, setProgress] = useState(0);
  const [captions, setCaptions] = useState([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const cancelRef = useRef(null);

  const handleFileSelect = useCallback((f) => {
    setFile(f);
    setCaptions([]);
    setStatus("waiting");
    setProgress(0);
    setIsGenerating(false);
  }, []);

  const handleFileRemove = useCallback(() => {
    if (cancelRef.current) cancelRef.current();
    setFile(null);
    setCaptions([]);
    setStatus("waiting");
    setProgress(0);
    setIsGenerating(false);
  }, []);

  const startProcessing = useCallback(async () => {
    if (!file) return;

    setStatus("uploading");
    setProgress(0);
    setCaptions([]);
    setIsGenerating(true);

    try {
      await uploadVideo(file);

      cancelRef.current = streamCaptions(
        // onStatus
        (statusKey, pct) => {
          setStatus(statusKey);
          setProgress(pct);
        },
        // onCaption
        (caption) => {
          setCaptions((prev) => [...prev, caption]);
        },
        // onComplete
        () => {
          setIsGenerating(false);
        }
      );
    } catch (err) {
      console.error("Processing error:", err);
      setStatus("waiting");
      setIsGenerating(false);
    }
  }, [file]);

  return {
    file,
    status,
    progress,
    captions,
    isGenerating,
    handleFileSelect,
    handleFileRemove,
    startProcessing,
  };
}
