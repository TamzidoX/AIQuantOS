interface PanelProps {
  title: string;
  children: React.ReactNode;
}

export function Panel({ title, children }: PanelProps) {
  return (
    <div className="flex flex-col rounded-lg border border-[var(--color-bg-panel)] bg-[var(--color-bg-secondary)] overflow-hidden">
      <div className="border-b border-[var(--color-bg-panel)] px-4 py-2 text-sm font-medium text-[var(--color-text-secondary)]">
        {title}
      </div>
      <div className="flex-1 p-4">{children}</div>
    </div>
  );
}
