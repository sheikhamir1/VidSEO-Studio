import { cn } from '../../utils/cn';
import { PRODUCT_NAME } from '../../constants';
import logoPng from '../../assets/logo.png';

/**
 * Brand logo (PNG) + product name.
 *
 * Use this everywhere the product identity appears: Sidebar, TopBar,
 * Landing header/footer, Settings, etc.
 */
export function BrandLogo({ className = '', size = 28, label = true }) {
  return (
    <span className={cn('flex items-center gap-2', className)}>
      <img
        src={logoPng}
        alt="VidSEO Studio"
        width={size}
        height={size}
        role="img"
      />
      {label && <span className="text-sm font-semibold">{PRODUCT_NAME}</span>}
    </span>
  );
}

export default BrandLogo;
