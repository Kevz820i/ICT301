import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import KnowledgeLibraryPage from "./KnowledgeLibraryPage.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const admin = { email: "admin@example.com", role: "admin" };

function documentItem(overrides = {}) {
  return {
    doc_id: "document-1",
    title: "Account protection guide",
    publisher: "Public Cyber Agency",
    uploaded_by: "Knowledge Administrator",
    file_size_bytes: 42,
    sync_status: "WAITING",
    uploaded_at: "2026-12-26T10:00:00Z",
    failure_detail: null,
    ...overrides,
  };
}

function response(json, ok = true) {
  return { ok, json: async () => json };
}

describe("knowledge library", () => {
  it("loads metadata as inert text and exposes processing failures", async () => {
    window.history.replaceState({}, "", "/admin/knowledge-base");
    const fetchMock = vi.fn().mockResolvedValue(response({
      items: [documentItem({
        sync_status: "FAILED",
        failure_detail: "The document could not be indexed.",
      })],
    }));
    vi.stubGlobal("fetch", fetchMock);
    render(<KnowledgeLibraryPage user={admin} onBack={vi.fn()} onSignOut={vi.fn()} />);

    expect(await screen.findByText("Account protection guide")).toBeInTheDocument();
    expect(screen.getByText("Public Cyber Agency")).toBeInTheDocument();
    expect(screen.getByText("Knowledge Administrator")).toBeInTheDocument();
    expect(screen.getByText("FAILED")).toBeInTheDocument();
    expect(screen.getByText("The document could not be indexed.")).toBeInTheDocument();
    expect(screen.getByText("Account protection guide").closest("a")).toBeNull();
  });

  it("submits attested multipart uploads with CSRF and displays validation errors", async () => {
    const user = userEvent.setup();
    document.cookie = "ict301_csrf=library-csrf;path=/";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(response({ items: [] }))
      .mockResolvedValueOnce(response({ detail: "This document has already been uploaded." }, false));
    vi.stubGlobal("fetch", fetchMock);
    render(<KnowledgeLibraryPage user={admin} onBack={vi.fn()} onSignOut={vi.fn()} />);

    await user.type(await screen.findByLabelText("Document title"), "Account protection");
    await user.type(screen.getByLabelText("Publisher"), "Public Cyber Agency");
    await user.upload(
      screen.getByLabelText(/Document \(PDF/),
      new window.File(["public guidance"], "guide.txt", { type: "text/plain" }),
    );
    await user.click(screen.getByRole("checkbox", { name: /I confirm this is public cybersecurity guidance/ }));
    expect(screen.getByLabelText("Document title")).toHaveValue("Account protection");
    expect(screen.getByLabelText("Publisher")).toHaveValue("Public Cyber Agency");
    expect(screen.getByRole("checkbox")).toBeChecked();
    expect(screen.getByLabelText(/Document \(PDF/).files[0].size).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Upload document" })).not.toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Upload document" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("This document has already been uploaded.");
    const [url, options] = fetchMock.mock.calls[1];
    expect(url).toBe("http://localhost:8000/admin/knowledge-base/documents");
    expect(options.headers["X-CSRF-Token"]).toBe("library-csrf");
    expect(options.headers["Content-Type"]).toBeUndefined();
    expect(options.body).toBeInstanceOf(window.FormData);
    expect(options.body.get("title")).toBe("Account protection");
    expect(options.body.get("public_cybersecurity")).toBe("true");
    expect(options.body.get("file").name).toBe("guide.txt");
  });

  it("syncs, retries, refreshes and requires confirmation before removal", async () => {
    const user = userEvent.setup();
    document.cookie = "ict301_csrf=library-action-csrf;path=/";
    const waiting = documentItem();
    const failed = documentItem({
      doc_id: "document-2",
      title: "Incident response guide",
      sync_status: "FAILED",
      failure_detail: "A retry is available.",
    });
    let documents = [waiting, failed];
    const fetchMock = vi.fn((url, options = {}) => {
      if (url.endsWith("/documents") && (!options.method || options.method === "GET")) {
        return Promise.resolve(response({ items: documents }));
      }
      if (url.endsWith("/document-1/sync")) {
        documents = [{ ...waiting, sync_status: "PROCESSING" }, failed];
        return Promise.resolve(response(documents[0]));
      }
      if (url.endsWith("/document-1/refresh")) {
        documents = [{ ...waiting, sync_status: "READY" }, failed];
        return Promise.resolve(response(documents[0]));
      }
      if (url.endsWith("/document-2/retry")) {
        documents = [documents[0], { ...failed, sync_status: "PROCESSING", failure_detail: null }];
        return Promise.resolve(response(documents[1]));
      }
      if (url.endsWith("/document-1/remove")) {
        expect(JSON.parse(options.body)).toEqual({ confirmed: true });
        documents = [documents[1]];
        return Promise.resolve(response({ status: "removed" }));
      }
      throw new Error(`Unexpected request: ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);
    const confirm = vi.spyOn(window, "confirm")
      .mockReturnValueOnce(false)
      .mockReturnValueOnce(true);
    render(<KnowledgeLibraryPage user={admin} onBack={vi.fn()} onSignOut={vi.fn()} />);

    const waitingRow = await screen.findByText("Account protection guide");
    const row = waitingRow.closest("tr");
    await user.click(within(row).getByRole("button", { name: "Sync" }));
    expect(await within(row).findByText("PROCESSING")).toBeInTheDocument();
    await user.click(within(row).getByRole("button", { name: "Refresh status" }));
    expect(await within(row).findByText("READY")).toBeInTheDocument();

    const failedRow = screen.getByText("Incident response guide").closest("tr");
    await user.click(within(failedRow).getByRole("button", { name: "Retry" }));
    expect(await within(failedRow).findByText("PROCESSING")).toBeInTheDocument();

    await user.click(within(row).getByRole("button", { name: "Remove" }));
    expect(confirm).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls.some(([url]) => url.endsWith("/document-1/remove"))).toBe(false);
    await user.click(within(row).getByRole("button", { name: "Remove" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Document removed.");
    expect(confirm).toHaveBeenCalledTimes(2);
    await waitFor(() => expect(screen.queryByText("Account protection guide")).not.toBeInTheDocument());
    expect(fetchMock.mock.calls.some(([url]) => url.endsWith("/document-2/retry"))).toBe(true);
  });
});
