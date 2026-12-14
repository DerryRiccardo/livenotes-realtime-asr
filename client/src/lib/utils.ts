import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

/** Gabungkan class Tailwind; class yang bentrok (mis. px-2 vs px-4) diambil yang terakhir. */
export const cn = (...inputs: ClassValue[]) => twMerge(clsx(inputs));
