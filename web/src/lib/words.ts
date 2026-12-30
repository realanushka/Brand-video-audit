/** Marks the words that differ between two drafts. The place in the text does not matter for the status; this is only for reading. */
import { diffArrays } from "diff";
import type { Line } from "./api";

export type Piece = { text: string; changed: boolean };
export type Shown = Line & { pieces: Piece[]; moved: boolean; changed: boolean };

const splitter = new Intl.Segmenter(undefined, { granularity: "word" });       // keeps Hindi and Telugu words whole
const plain = (t: string) => t.normalize("NFC").toLowerCase().replace(/’/g, "'");

export function markWords(before: Line[], after: Line[]): [Shown[], Shown[]] {
  const cut = (lines: Line[]) => lines.map((l) => [...splitter.segment(l.text)].map((s) => ({ text: s.segment, word: !!s.isWordLike })));
  const sides = [cut(before), cut(after)], words = sides.map((side) => side.flat().filter((s) => s.word).map((s) => plain(s.text)));
  const flags: boolean[][] = [[], []];
  for (const part of diffArrays(words[0], words[1])) {
    if (!part.added) flags[0].push(...part.value.map(() => !!part.removed));
    if (!part.removed) flags[1].push(...part.value.map(() => !!part.added));
  }
  const key = (line: { text: string; word: boolean }[]) => line.filter((s) => s.word).map((s) => plain(s.text)).join(" ");
  return [before, after].map((lines, side) => {
    const other = new Set(sides[1 - side].map(key));
    let n = 0;
    return lines.map((line, i): Shown => {
      const pieces = sides[side][i].map((s) => ({ text: s.text, changed: s.word && flags[side][n++] }));
      const touched = pieces.some((p) => p.changed), moved = touched && other.has(key(sides[side][i]));
      return { ...line, moved, changed: touched && !moved, pieces: moved ? pieces.map((p) => ({ ...p, changed: false })) : pieces };
    });
  }) as [Shown[], Shown[]];
}
