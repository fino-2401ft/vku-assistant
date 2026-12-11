import { MailIcon, PhoneIcon, PinIcon } from "./icons";

export function TopBar() {
  return (
    <div className="bg-vku-navy-dark text-xs text-white/80">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-2">
        <div className="flex flex-wrap items-center gap-x-5 gap-y-1">
          <span className="hidden items-center gap-1.5 md:flex">
            <PinIcon width={14} height={14} /> 470 Tran Dai Nghia, Ngu Hanh Son, Da Nang
          </span>
          <span className="flex items-center gap-1.5">
            <PhoneIcon width={14} height={14} /> 0236.3.667.117
          </span>
          <span className="hidden items-center gap-1.5 sm:flex">
            <MailIcon width={14} height={14} /> info@vku.udn.vn
          </span>
        </div>
        <div className="flex items-center gap-3">
          <span className="hidden lg:inline">Student project · Not the official VKU website</span>
          <span className="rounded bg-vku-red px-2 py-0.5 font-semibold text-white">EN</span>
        </div>
      </div>
    </div>
  );
}
