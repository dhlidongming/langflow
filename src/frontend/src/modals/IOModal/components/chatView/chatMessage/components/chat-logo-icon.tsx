import LangflowLogo from "@/assets/LangflowLogo.svg?react";
import DhgateTarsLogo from "@/assets/DhgateTarsLogo.svg?react";

export default function LogoIcon() {
  return (
    <div className="relative flex h-8 w-8 items-center justify-center rounded-md bg-muted">
      <div className="flex h-8 w-8 items-center justify-center">
        <DhgateTarsLogo className="absolute h-[18px] w-[18px]" />
      </div>
    </div>
  );
}
