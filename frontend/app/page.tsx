"use client";

import { useState, useEffect, useCallback } from "react";
import Sidebar, { type TabKey } from "@/components/Sidebar";
import ChatWorkspace from "@/components/ChatWorkspace";
import DashboardView from "@/components/DashboardView";
import DocumentsView from "@/components/DocumentsView";
import EvaluationView from "@/components/EvaluationView";
import PrivacyView from "@/components/PrivacyView";
import {
  API_BASE,
  type DocumentInfo,
  type EvaluationResponse,
  type SystemStatus,
} from "@/lib/types";

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<TabKey>("chat");
  const [dark, setDark] = useState(false);
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
  const [evalData, setEvalData] = useState<EvaluationResponse | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  const fetchAll = useCallback(async () => {
    try {
      const [sResp, dResp, eResp] = await Promise.all([
        fetch(`${API_BASE}/api/system/status`),
        fetch(`${API_BASE}/api/documents`),
        fetch(`${API_BASE}/api/evaluation/results`),
      ]);
      if (sResp.ok) {
        const s: SystemStatus = await sResp.json();
        setStatus(s);
        if (s.default_doc_id && !selectedDocId) setSelectedDocId(s.default_doc_id);
      }
      if (dResp.ok) {
        const docs: DocumentInfo[] = await dResp.json();
        setDocuments(docs);
        if (docs.length > 0 && (!selectedDocId || !docs.some((d) => d.doc_id === selectedDocId))) {
          setSelectedDocId(docs[0].doc_id);
        }
      }
      if (eResp.ok) {
        setEvalData(await eResp.json());
      }
    } catch {
      // Backend may be starting up
    }
  }, [selectedDocId]);

  useEffect(() => {
    fetchAll();
    const interval = setInterval(fetchAll, 15000);
    return () => clearInterval(interval);
  }, [fetchAll]);

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <Sidebar
        activeTab={activeTab}
        onSelect={setActiveTab}
        status={status}
        dark={dark}
        onToggleTheme={() => setDark((d) => !d)}
      />
      <main className="flex min-w-0 flex-1 flex-col overflow-hidden">
        {activeTab === "chat" && (
          <ChatWorkspace
            documents={documents}
            selectedDocId={selectedDocId}
            onSelectDoc={setSelectedDocId}
            onQueryComplete={fetchAll}
          />
        )}
        {activeTab === "dashboard" && <DashboardView status={status} onRefresh={fetchAll} />}
        {activeTab === "documents" && (
          <DocumentsView
            documents={documents}
            onRefresh={fetchAll}
            onSelectForChat={(docId) => {
              setSelectedDocId(docId);
              setActiveTab("chat");
            }}
          />
        )}
        {activeTab === "evaluation" && <EvaluationView data={evalData} />}
        {activeTab === "privacy" && <PrivacyView status={status} />}
      </main>
    </div>
  );
}
