import { useEffect, useRef } from "react";
import type { Highlight } from "../../api/client";
import { PageViewer } from "../intake/PageViewer";

export type SourceView = {
  title: string;
  documentId: string;
  filename: string;
  page: number;
  highlight?: Highlight | null;
  sourceText?: string;
};

/** The source page of a term, with its text highlighted (FR-203). Escape or Close returns focus. */
export function SourceDrawer({ view, onClose }: { view: SourceView; onClose: () => void }) {
  const closeRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const opener = document.activeElement as HTMLElement | null;
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      opener?.focus();
    };
  }, [onClose]);

  return (
    <div className="drawer-backdrop">
      <div className="drawer" role="dialog" aria-modal="true" aria-labelledby="source-title">
        <div className="drawer-head">
          <h2 id="source-title">{view.title}</h2>
          <button ref={closeRef} type="button" className="button secondary small" onClick={onClose}>
            Close
          </button>
        </div>
        <PageViewer
          documentId={view.documentId}
          filename={view.filename}
          page={view.page}
          highlight={view.highlight ?? null}
          sourceText={view.sourceText ?? ""}
        />
      </div>
    </div>
  );
}
