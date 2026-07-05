interface FooterProps {
  copyright?: string;
  developer?: string;
  footerLinkUrl?: string;
}

export function Footer({ copyright, developer, footerLinkUrl }: FooterProps) {
  return (
    <footer className="mt-auto border-t border-surface-border bg-surface-elevated px-6 py-3">
      <p className="text-center text-sm text-gray-400">
        {footerLinkUrl ? (
          <a href={footerLinkUrl} target="_blank" rel="noreferrer" className="text-accent hover:underline">
            {copyright ?? "A Project by Tamzid Hossain Patowary"}
          </a>
        ) : (
          copyright ?? "A Project by Tamzid Hossain Patowary"
        )}
        {developer && (
          <span>
            {" "}
            | Developer:{" "}
            <a href="#developer" className="text-accent hover:underline">
              {developer}
            </a>
          </span>
        )}
      </p>
    </footer>
  );
}
