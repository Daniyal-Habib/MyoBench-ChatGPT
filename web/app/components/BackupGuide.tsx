"use client";
import { useState } from "react";
import { Box, Select, useApp } from "../lib";

export function BackupGuide() {
  const { go, settings } = useApp();
  const [platform, setPlatform] = useState("posix");
  const python =
    platform === "windows"
      ? ".\\.venv\\Scripts\\python.exe"
      : ".venv/bin/python";
  return (
    <Box
      title="Backup and export"
      tools={
        <button className="link" onClick={() => go("Exports")}>
          Open exports
        </button>
      }
    >
      <p>
        For individual files, download a completed analysis in Exports or open
        Datasets for observations and quality reports. To move the whole
        workspace, create a private backup. It contains unencrypted data and
        excludes unconfirmed previews.
      </p>
      <details className="backup-guide">
        <summary>Backup and restore commands</summary>
        <div className="stack">
          <p>
            Stop the server and other writers first. Run these commands from the
            project folder with the same <code>MYOBENCH_HOME</code> used by the
            app. The current workspace is <code>{settings.storage}</code>.
          </p>
          <Select
            label="Terminal"
            value={platform}
            onChange={setPlatform}
            options={[
              ["posix", "macOS or Linux"],
              ["windows", "Windows PowerShell"],
            ]}
          />
          <div>
            <b>Back up to a new folder outside the workspace</b>
            <pre>
              {python} -m myobench.maintenance backup ../myobench-backup
            </pre>
          </div>
          <div>
            <b>Restore a trusted backup to a new folder</b>
            <pre>
              {python} -m myobench.maintenance restore ../myobench-backup
              ../myobench-restored
            </pre>
          </div>
          <p>
            Restore verifies the checksums. Set <code>MYOBENCH_HOME</code> to
            the absolute path of the restored folder before restarting the app.
          </p>
        </div>
      </details>
    </Box>
  );
}
