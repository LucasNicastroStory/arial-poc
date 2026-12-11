import { useQuery } from "@tanstack/react-query";
import { pageImage, type Highlight } from "../../api/client";

/** A rendered PDF page with the field's source text outlined (FR-107). */
export function PageViewer({
  documentId,
  filename,
  page,
  highlight,
  sourceText,
}: {
  documentId: string;
  filename: string;
  page: number;
  highlight: Highlight | null | undefined;
  sourceText: string;
}) {
  const image = useQuery({
    queryKey: ["page-image", documentId, page],
    queryFn: () => pageImage(documentId, page),
    staleTime: Infinity,
  });

  return (
    <figure className="viewer">
      <figcaption>
        <span className="strong">{filename}</span> · page {page}
      </figcaption>
      <div
        className="page-frame"
        tabIndex={0}
        role="region"
        aria-label={`${filename}, page ${page} (scrollable)`}
      >
        {image.data ? (
          <div
            className="page"
            style={
              highlight ? { aspectRatio: `${highlight.width} / ${highlight.height}` } : undefined
            }
          >
            <img src={image.data} alt={`${filename}, page ${page}`} />
            {highlight?.boxes.map((b, i) => (
              <span
                key={i}
                className="hl"
                data-testid="highlight"
                style={{
                  left: `${(b.x0 / highlight.width) * 100}%`,
                  top: `${(b.top / highlight.height) * 100}%`,
                  width: `${((b.x1 - b.x0) / highlight.width) * 100}%`,
                  height: `${((b.bottom - b.top) / highlight.height) * 100}%`,
                }}
              />
            ))}
          </div>
        ) : image.isError ? (
          <p className="empty">The page could not be shown.</p>
        ) : (
          <p className="empty">Loading page…</p>
        )}
      </div>
      <blockquote className="source">
        <span className="sub">Source text</span>
        {sourceText}
        {highlight ? null : <span className="sub warn-text"> (not found on this page)</span>}
      </blockquote>
    </figure>
  );
}
