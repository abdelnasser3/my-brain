import { useQuery } from "@tanstack/react-query";
import { Lightbulb, Pencil, Pin, Plus, Search, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Badge, Button, Card, EmptyState, Field, Input, Loading, Modal, PageHeader, Segmented, Textarea } from "../components/ui";
import { api } from "../lib/api";
import { useSave } from "../lib/hooks";
import type { Note } from "../lib/types";
import { cn, fmtDate } from "../lib/utils";

interface Form { id?: number; title: string; content: string; kind: Note["kind"]; tags: string; pinned: boolean }
const kindColor = { note: "gray", idea: "amber", thought: "primary" } as const;

export default function Notes() {
  const { t } = useTranslation();
  const [kind, setKind] = useState<"" | Note["kind"]>("");
  const [q, setQ] = useState("");
  const [form, setForm] = useState<Form | null>(null);
  const notes = useQuery({ queryKey: ["notes", kind, q], queryFn: () => api.get<Note[]>("/api/notes", { kind, q }) });
  const create = useSave("post", ["notes"]);
  const patch = useSave("patch", ["notes"]);
  const del = useSave("del", ["notes"]);

  const submit = () => {
    if (!form) return;
    const body = { title: form.title, content: form.content, kind: form.kind, pinned: form.pinned, tags: form.tags.split(",").map((x) => x.trim()).filter(Boolean) };
    const done = { onSuccess: () => setForm(null) };
    if (form.id) patch.mutate({ path: `/api/notes/${form.id}`, body }, done);
    else create.mutate({ path: "/api/notes", body }, done);
  };

  return (
    <div className="space-y-5">
      <PageHeader title={t("notes.title")} actions={<Button onClick={() => setForm({ title: "", content: "", kind: kind || "note", tags: "", pinned: false })}><Plus className="h-4 w-4" />{t("notes.add")}</Button>} />
      <div className="flex flex-wrap items-center gap-2">
        <Segmented value={kind} onChange={setKind} options={[{ value: "", label: t("common.all") }, ...(["note", "idea", "thought"] as const).map((k) => ({ value: k, label: t(`notes.kinds.${k}`) }))]} />
        <div className="relative ms-auto">
          <Search className="pointer-events-none absolute start-3 top-1/2 h-4 w-4 -translate-y-1/2 text-subtle" />
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("common.search")} className="h-9 w-56 ps-9" />
        </div>
      </div>
      {notes.isLoading ? <Loading /> : !notes.data?.length ? <Card><EmptyState icon={<Lightbulb className="h-6 w-6" />} title={t("common.empty")} /></Card> : (
        <div className="columns-1 gap-4 sm:columns-2 lg:columns-3">
          {notes.data.map((n) => (
            <Card key={n.id} className="group mb-4 break-inside-avoid p-4">
              <div className="mb-2 flex items-center gap-2">
                <Badge color={kindColor[n.kind]}>{t(`notes.kinds.${n.kind}`)}</Badge>
                {n.pinned && <Pin className="h-3.5 w-3.5 text-primary" />}
                <span className="ms-auto text-xs text-subtle">{fmtDate(n.updated_at)}</span>
              </div>
              {n.title && <h3 className="mb-1 font-semibold" dir="auto">{n.title}</h3>}
              <p className="whitespace-pre-wrap text-sm text-subtle" dir="auto">{n.content}</p>
              {n.tags.length > 0 && <div className="mt-2 flex flex-wrap gap-1">{n.tags.map((tg) => <Badge key={tg}>#{tg}</Badge>)}</div>}
              <div className="mt-2 flex justify-end opacity-100 sm:opacity-0 sm:group-hover:opacity-100">
                <Button variant="ghost" size="icon" onClick={() => patch.mutate({ path: `/api/notes/${n.id}`, body: { pinned: !n.pinned } })} title={t("notes.pin")}><Pin className={cn("h-4 w-4", n.pinned && "text-primary")} /></Button>
                <Button variant="ghost" size="icon" onClick={() => setForm({ id: n.id, title: n.title, content: n.content, kind: n.kind, tags: n.tags.join(", "), pinned: n.pinned })}><Pencil className="h-4 w-4" /></Button>
                <Button variant="ghost" size="icon" onClick={() => confirm(t("common.confirmDelete")) && del.mutate({ path: `/api/notes/${n.id}` })}><Trash2 className="h-4 w-4" /></Button>
              </div>
            </Card>
          ))}
        </div>
      )}
      <Modal open={!!form} onOpenChange={(o) => !o && setForm(null)} title={form?.id ? t("common.edit") : t("notes.add")} wide
        footer={<><Button variant="ghost" onClick={() => setForm(null)}>{t("common.cancel")}</Button><Button onClick={submit} loading={create.isPending || patch.isPending} disabled={!form?.title.trim() && !form?.content.trim()}>{t("common.save")}</Button></>}>
        {form && (
          <div className="space-y-4">
            <Segmented value={form.kind} onChange={(k) => setForm({ ...form, kind: k })} options={(["note", "idea", "thought"] as const).map((k) => ({ value: k, label: t(`notes.kinds.${k}`) }))} />
            <Field label={t("common.title")}><Input dir="auto" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
            <Textarea dir="auto" autoFocus rows={8} placeholder={t("notes.content")} value={form.content} onChange={(e) => setForm({ ...form, content: e.target.value })} />
            <Field label={t("notes.tags")}><Input dir="auto" value={form.tags} onChange={(e) => setForm({ ...form, tags: e.target.value })} /></Field>
          </div>
        )}
      </Modal>
    </div>
  );
}
