import DOMPurify from "dompurify";

function looksLikeHtml(input: string): boolean {
  // Fast pre-check: if there’s no tag-shaped substring, it’s not HTML
  if (!/[<][a-zA-Z!/]/.test(input)) return false;

  // Robust parse check
  const doc = new DOMParser().parseFromString(input, "text/html");

  // If the parser produced any element nodes in body, it's HTML-like
  // (text-only returns 0 element children)
  return doc.body.childElementCount > 0;
}

export function renderRichText(content: string, className?: string) {
  const trimmed = content.trim();
  if (!trimmed) return null;

  if (!looksLikeHtml(trimmed)) {
    return (
      <div className={className ?? "whitespace-pre-wrap"}>
        {trimmed}
      </div>
    );
  }

  const clean = DOMPurify.sanitize(trimmed, {
    // keep it conservative; extend if your content needs more
    USE_PROFILES: { html: true },
  });

  return (
    <div
      className={className}
      dangerouslySetInnerHTML={{ __html: clean }}
    />
  );
}
