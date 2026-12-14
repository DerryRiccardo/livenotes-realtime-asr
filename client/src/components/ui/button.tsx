import { cva, type VariantProps } from 'class-variance-authority';
import { forwardRef, type ButtonHTMLAttributes } from 'react';

import { cn } from '@/lib/utils';

const buttonVariants = cva(
  'inline-flex cursor-pointer items-center justify-center gap-2 rounded-xl font-medium transition-all duration-150 focus-visible:ring-2 focus-visible:ring-accent/40 focus-visible:outline-none active:scale-[0.97] disabled:pointer-events-none disabled:opacity-40',
  {
    variants: {
      variant: {
        primary: 'bg-ink text-white shadow-[0_6px_16px_-6px_rgb(17_17_19/0.5)] hover:bg-ink/90',
        danger: 'bg-rec text-white shadow-[0_6px_16px_-6px_rgb(229_72_77/0.6)] hover:bg-rec/90',
        secondary: 'border border-line bg-surface text-ink hover:bg-subtle',
        ghost: 'text-muted hover:bg-subtle hover:text-ink',
      },
      size: {
        sm: 'h-8 px-3 text-[13px]',
        md: 'h-10 px-4 text-sm',
        icon: 'size-9',
        round: 'size-12 rounded-full',
      },
    },
    defaultVariants: { variant: 'secondary', size: 'md' },
  }
);

export interface ButtonProps
  extends ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button ref={ref} className={cn(buttonVariants({ variant, size }), className)} {...props} />
  )
);
Button.displayName = 'Button';
