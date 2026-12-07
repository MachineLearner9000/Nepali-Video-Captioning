/**
 * API service layer — clearly separated for future backend integration.
 * Replace mock implementations with real HTTP calls when the backend is ready.
 */

const STATUS_SEQUENCE = [
  { key: "uploading", duration: 1200 },
  { key: "extracting", duration: 2000 },
  { key: "vision", duration: 2500 },
  { key: "generating", duration: 3000 },
  { key: "complete", duration: 0 },
];

/**
 * Simulate uploading a video file.
 * Replace with: POST /api/videos/upload
 */
export async function uploadVideo(file) {
  return new Promise((resolve) => {
    setTimeout(() => {
      resolve({ id: "mock-video-001", filename: file.name });
    }, 1200);
  });
}

/**
 * Simulate processing the video through the model.
 * Replace with: WebSocket or SSE endpoint /api/captions/stream
 *
 * @param {function} onStatus - called with (statusKey, progressPercent)
 * @param {function} onCaption - called with each new caption object
 * @param {function} onComplete - called when all captions are done
 */
export function streamCaptions(onStatus, onCaption, onComplete) {
  let cancelled = false;
  let totalDuration = STATUS_SEQUENCE.reduce((sum, s) => sum + s.duration, 0);
  let elapsed = 0;

  const runSequence = async () => {
    for (const step of STATUS_SEQUENCE) {
      if (cancelled) return;

      onStatus(step.key, Math.min((elapsed / totalDuration) * 100, 100));

      if (step.duration > 0) {
        await delay(step.duration);
        elapsed += step.duration;
      }
    }

    if (!cancelled) {
      // For now, without a real model, we do not stream fake captions.
      // When the real backend is connected, you would call onCaption() here 
      // with the actual results from the model.
      onCaption({ 
        timestamp: "00:00", 
        text: "System: Model integration pending. Please connect the trained model backend to view real captions." 
      });
      
      onStatus("complete", 100);
      onComplete();
    }
  };

  runSequence();

  return () => {
    cancelled = true;
  };
}

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
