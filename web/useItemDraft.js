import { useEffect, useRef, useState } from "react";

const editableFields = [
  "scenes",
  "caption",
  "prompts",
  "voice",
  "silent",
  "subid",
  "affiliate_url",
  "link_checked",
];
function withSceneIds(item) {
  return {
    ...item,
    scenes: item.scenes.map((scene) => ({
      ...scene,
      id: scene.id || crypto.randomUUID(),
    })),
  };
}

export default function useItemDraft(item) {
  const key = "aff-studio:draft:" + item.id;
  const [initial] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      if (
        saved?.id === item.id &&
        Number.isInteger(saved.version) &&
        Array.isArray(saved.scenes) &&
        saved.prompts
      ) {
        return { value: withSceneIds({ ...item, ...saved }), dirty: true };
      }
    } catch {
      /* Missing or corrupt browser storage falls back to the server copy. */
    }
    return { value: withSceneIds(item), dirty: false };
  });
  const [draft, setDraft] = useState(initial.value);
  const [dirty, setDirty] = useState(initial.dirty);
  const [storageError, setStorageError] = useState("");
  const current = useRef(initial.value);
  const isDirty = useRef(initial.dirty);

  function persist(value) {
    try {
      const saved = Object.fromEntries(
        ["id", "version", ...editableFields].map((field) => [
          field,
          value[field],
        ]),
      );
      localStorage.setItem(key, JSON.stringify(saved));
      setStorageError("");
    } catch {
      setStorageError(
        "Trình duyệt chưa lưu được bản nháp. Hãy lưu lên máy chủ trước khi rời trang.",
      );
    }
  }
  function edit(values) {
    const next = { ...current.current, ...values };
    current.current = next;
    isDirty.current = true;
    persist(next);
    setDraft(next);
    setDirty(true);
  }
  function discard() {
    // Deleting only the local draft leaves server data and approvals intact.
    try {
      localStorage.removeItem(key);
    } catch {
      setStorageError("Không xóa được bản nháp trên trình duyệt.");
      return;
    }
    const value = withSceneIds(item);
    current.current = value;
    isDirty.current = false;
    setDraft(value);
    setDirty(false);
    setStorageError("");
  }
  function acceptSaved(updated, submitted) {
    const latest = current.current;
    if (latest !== submitted) {
      // Preserve edits typed while the save request was in flight.
      const pending = Object.fromEntries(
        editableFields
          .filter(
            (field) =>
              JSON.stringify(latest[field]) !==
              JSON.stringify(submitted[field]),
          )
          .map((field) => [field, latest[field]]),
      );
      const rebased = { ...withSceneIds(updated), ...pending };
      current.current = rebased;
      isDirty.current = true;
      setDirty(true);
      persist(rebased);
      setDraft(rebased);
      return false;
    }
    current.current = withSceneIds(updated);
    isDirty.current = false;
    setDraft(current.current);
    setDirty(false);
    try {
      localStorage.removeItem(key);
      setStorageError("");
    } catch {
      setStorageError(
        "Đã lưu lên máy chủ nhưng chưa xóa được bản nháp cũ trong trình duyệt.",
      );
    }
    return true;
  }
  useEffect(() => {
    if (!isDirty.current) {
      current.current = withSceneIds(item);
      setDraft(current.current);
    }
  }, [item]);
  useEffect(() => {
    if (!storageError) return;
    const warn = (event) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [storageError]);
  return { draft, dirty, edit, discard, acceptSaved, current, storageError };
}
