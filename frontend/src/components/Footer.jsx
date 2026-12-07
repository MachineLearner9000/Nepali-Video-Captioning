export default function Footer() {
  return (
    <footer className="border-t border-border bg-white">
      <div className="max-w-7xl mx-auto px-6 py-8 text-center">
        <p className="text-[14px] font-medium text-text-primary mb-1">
          Nepali Video Captioning System
        </p>
        <p className="text-[13px] text-text-muted">
          Seven Semester· Department of Artificial Intelligence.
        </p>
        <p className="text-[12px] text-text-muted mt-3">
          © {new Date().getFullYear()} All rights reserved.
        </p>
      </div>
    </footer>
  );
}
