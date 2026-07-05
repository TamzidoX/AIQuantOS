interface BrandLogoProps {
  appName?: string;
  subtitle?: string;
  centered?: boolean;
  compact?: boolean;
  className?: string;
  showText?: boolean;
}

export function BrandLogo({
  appName = "AI Quant OS",
  subtitle = "Secure trading workspace",
  centered = false,
  compact = false,
  className = "",
  showText = true,
}: BrandLogoProps) {
  return (
    <div className={`flex items-center ${centered ? "justify-center text-center" : ""} ${className}`}>
      <div className="relative flex-shrink-0">
        <div className="logo-mark flex items-center justify-center rounded-full border border-white/10 bg-gradient-to-br from-sky-500/90 via-cyan-500/80 to-emerald-400/80 shadow-[0_0_45px_rgba(56,189,248,0.25)]">
          <div className="logo-ring absolute inset-0 rounded-full border border-white/20" />
          <svg
            viewBox="0 0 96 96"
            className={`${compact ? "h-8 w-8 sm:h-9 sm:w-9" : "h-12 w-12 sm:h-14 sm:w-14"}`}
            role="img"
            aria-label={`${appName} logo`}
          >
            <path
              d="M24 68L44 30L60 46L72 34"
              fill="none"
              stroke="white"
              strokeWidth="7"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            <circle cx="24" cy="68" r="6" fill="#f8fafc" />
            <circle cx="72" cy="34" r="6" fill="#f8fafc" />
            <path d="M36 24h18" stroke="white" strokeWidth="6" strokeLinecap="round" />
            <path d="M44 18v14" stroke="white" strokeWidth="6" strokeLinecap="round" />
          </svg>
        </div>
      </div>
      {showText ? (
        <div className={`${centered ? "mt-3" : "ml-3"} flex flex-col ${centered ? "items-center" : "items-start"}`}>
          <span className="text-base font-semibold tracking-tight text-white sm:text-lg">{appName}</span>
          <span className="text-[11px] uppercase tracking-[0.28em] text-slate-400">{subtitle}</span>
        </div>
      ) : null}
    </div>
  );
}
