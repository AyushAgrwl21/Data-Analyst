/**
 * Utility: merge Tailwind class names safely.
 * Combines clsx (conditional classes) + tailwind-merge (conflict resolution).
 */

import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}
