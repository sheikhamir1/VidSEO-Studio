import { cn } from '../../utils/cn';
import { PRODUCT_NAME } from '../../constants';

/**
 * Brand logo text only.
 *
 * Use this everywhere the product identity appears: Sidebar, TopBar,
 * Landing header/footer, Settings, etc.
 */
export function BrandLogo({ className = '', label = true }) {
  return (
    <span className={cn('flex items-center gap-2', className)}>
      {label && <span className="text-sm font-semibold">{PRODUCT_NAME}</span>}
    </span>
  );
}

export default BrandLogo;
