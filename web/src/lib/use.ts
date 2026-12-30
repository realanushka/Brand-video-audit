"use client";
import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import { call, wrong } from "./api";

/** Load data, and load it again with reload(). `every` = seconds between checks; 0 = once. */
export function useLoad<T>(path: string | null, every = 0) {
  const [state, setState] = useState<{ path: string | null; data?: T; error?: string }>({ path });
  const [turn, setTurn] = useState(0);
  const reload = useCallback(() => setTurn((n) => n + 1), []);
  useEffect(() => {
    if (!path) return;
    let open = true;
    const get = () => call<T>(path).then(
      (data) => open && setState({ path, data }),
      (e) => open && setState((old) => ({ path, data: old.path === path ? old.data : undefined, error: wrong(e) })));
    get();
    const timer = every ? setInterval(get, every * 1000) : undefined;
    return () => { open = false; clearInterval(timer); };
  }, [path, every, turn]);
  const mine = state.path === path;
  return { data: mine ? state.data : undefined, error: mine ? state.error : undefined, reload };
}

/** The reviewer's name is remembered in this browser only. It is not a login. */
const KEY = "reviewer", CHANGED = "reviewer-changed";
const watch = (f: () => void) => { window.addEventListener(CHANGED, f); return () => window.removeEventListener(CHANGED, f); };
export function useName(): [string, (v: string) => void] {
  const name = useSyncExternalStore(watch, () => localStorage.getItem(KEY) ?? "", () => "");
  return [name, (v) => { localStorage.setItem(KEY, v); window.dispatchEvent(new Event(CHANGED)); }];
}
