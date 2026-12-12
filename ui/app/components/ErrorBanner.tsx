import { ClosePath, IconButton } from "@/app/components/IconButton";

/** A failure surfaced to the user, announced to assistive tech as it appears. Hand over onDismiss
 *  to let whoever owns the error clear it; the button sits outside the alert so only the message
 *  is announced. */
export function ErrorBanner({ message, onDismiss }: { message: string; onDismiss?: () => void }) {
  return (
    <div className="stamp-ink flex shrink-0 items-center gap-3 px-3 py-2 font-mono text-xs">
      <p className="min-w-0 flex-1" role="alert">
        {message}
      </p>
      {onDismiss && (
        <IconButton label="Dismiss error" onClick={onDismiss} size="sm">
          {ClosePath}
        </IconButton>
      )}
    </div>
  );
}
