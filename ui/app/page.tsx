"use client";

import { useState } from "react";
import { api } from "@/app/api/client";
import { ChatPanel } from "@/app/components/ChatPanel";
import { Composer } from "@/app/components/Composer";
import { ConnectModel } from "@/app/components/ConnectModel";
import { ContextModal } from "@/app/components/ContextModal";
import { ErrorBanner } from "@/app/components/ErrorBanner";
import { IconButton, MenuPath, MoonPath, SunPath } from "@/app/components/IconButton";
import { Rail } from "@/app/components/Rail";
import { Slides } from "@/app/components/Slides";
import { useConversation } from "@/app/hooks/useConversation";
import { useModel } from "@/app/hooks/useModel";
import { useProjects } from "@/app/hooks/useProjects";
import { useTheme } from "@/app/hooks/useTheme";

export default function Home() {
  const [railOpen, setRailOpen] = useState(false);
  const [contextOpen, setContextOpen] = useState(false);
  const [picked, setPicked] = useState<string | null>(null);

  const projects = useProjects();
  // A picked project that no longer exists (deleted elsewhere, or not yet loaded) falls back
  // to the first project below - clearing it here, during render, is the set-during-render
  // pattern React re-runs before commit, not a bug.
  if (picked && !projects.projects.some((p) => p.id === picked)) setPicked(null);
  const selectedId = picked ?? projects.projects[0]?.id ?? null;
  const selectedProject = projects.projects.find((p) => p.id === selectedId);
  const { clearError, deck, error, loading, messages, pending, send } = useConversation(selectedId);
  const { dark, toggle: toggleTheme } = useTheme();
  const model = useModel();

  const downloadable = !pending && deck?.complete ? selectedId : null;
  const toggleRail = () => setRailOpen((open) => !open);

  // First run: no key yet. Show the one-box setup and nothing else until a key lands.
  if (model.status?.configured === false) {
    return <ConnectModel error={model.error} onConnect={model.connect} />;
  }

  return (
    <div className="flex h-dvh overflow-hidden">
      <div
        aria-hidden
        className={`fixed inset-0 z-20 bg-ink-faint transition-opacity lg:hidden ${
          railOpen ? "opacity-100" : "pointer-events-none opacity-0"
        }`}
        onClick={() => setRailOpen(false)}
      />

      <Rail
        onSelect={setPicked}
        onToggle={toggleRail}
        open={railOpen}
        projects={projects}
        selectedId={selectedId}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 shrink-0 items-center gap-3 border-b border-ink px-3">
          {!railOpen && (
            <IconButton label="Open projects" onClick={toggleRail}>
              {MenuPath}
            </IconButton>
          )}
          {/* eslint-disable-next-line @next/next/no-img-element -- a static public asset in a static export; no image optimizer to use */}
          <img src="/standup.png" alt="Standup" className="h-14 w-14 object-contain" />
          <div className="ml-auto flex items-center gap-3">
            {downloadable && (
              <a className="control" download href={api.deckFileUrl(downloadable)}>
                Download .pptx
              </a>
            )}
            <IconButton
              label={dark ? "Switch to light mode" : "Switch to dark mode"}
              onClick={toggleTheme}
            >
              {dark ? SunPath : MoonPath}
            </IconButton>
          </div>
        </header>

        <div className="flex min-h-0 flex-1 flex-col gap-4 p-4 lg:flex-row">
          <section className="flex min-h-0 flex-1 flex-col gap-4 lg:w-96 lg:flex-none">
            <ChatPanel
              loading={loading}
              messages={messages}
              onAddContext={selectedId ? () => setContextOpen(true) : undefined}
              pending={pending}
              projectName={selectedProject?.name ?? null}
            />
            {error && <ErrorBanner message={error} onDismiss={clearError} />}
            <Composer disabled={!selectedId || pending} onSend={send} />
          </section>

          <Slides deck={deck} pending={pending} />
        </div>
      </div>

      {contextOpen && selectedId && (
        <ContextModal onClose={() => setContextOpen(false)} projectId={selectedId} />
      )}
    </div>
  );
}
