import { cn } from '../../utils/cn';
import { PRODUCT_NAME } from '../../constants';

/**
 * Brand logo mark (inline SVG) + product name.
 *
 * Use this everywhere the product identity appears: Sidebar, TopBar,
 * Landing header/footer, Settings, etc.
 */
export function BrandLogo({ className = '', size = 28, label = true }) {
  return (
    <span className={cn('flex items-center gap-2', className)}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 64 64"
        fill="none"
        role="img"
        aria-label="VidSEO Studio"
      >
        <defs>
          <linearGradient id="vidseo-gradient" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#7C3AED" />
            <stop offset="50%" stopColor="#4F46E5" />
            <stop offset="100%" stopColor="#0891B2" />
          </linearGradient>
        </defs>
        {/* V = Vid / video monitor frame */}
        <path
          d="M10 6 L10 58 L32 6 L54 58 L54 6"
          stroke="url(#vidseo-gradient)"
          strokeWidth={5}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {/* Play triangle inside the V (video) */}
        <path d="M26 22 L36 32 L26 42 Z" fill="#FFFFFF" />
        {/* SEO magnifying glass */}
        <circle cx="42" cy="44" r="6" stroke="url(#vidseo-gradient)" strokeWidth={3} />
        <line x1={46} y1={48} x2={50} y2={52} stroke="url(#vidseo-gradient)" strokeWidth={3} strokeLinecap="round" />
        {/* Rising SEO trend dots */}
        <circle cx={22} cy={48} r={1.5} fill="url(#vidseo-gradient)" />
        <circle cx={28} cy={42} r={1.5} fill="url(#vidseo-gradient)" />
        <circle cx={34} cy={36} r={1.5} fill="url(#vidseo-gradient)" />
      </svg>
      {label && <span className="text-sm font-semibold">{PRODUCT_NAME}</span>}
    </span>
  );
}

export default BrandLogo;
