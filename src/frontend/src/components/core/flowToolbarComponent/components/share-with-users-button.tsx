import ForwardedIconComponent from "@/components/common/genericIconComponent";
import ShadTooltip from "@/components/common/shadTooltipComponent";
import ShareWithUsersModal from "@/modals/shareWithUsersModal";
import useFlowStore from "@/stores/flowStore";

const ShareWithUsersButton = ({ open, setOpen }) => {
  const ShareIcon = () => (
    <ForwardedIconComponent name="Users" className="h-4 w-4 transition-all" />
  );

  const ButtonLabel = () => <span className="hidden md:block whitespace-nowrap">分享给用户</span>;

  const currentFlow = useFlowStore((state) => state.currentFlow);

  const ActiveButton = () => (
    <div
      data-testid="share-with-users-btn-flow"
      className="relative inline-flex h-8 w-auto min-w-fit items-center justify-center gap-1.5 rounded px-3 py-1.5 text-sm font-semibold text-foreground transition-all duration-150 ease-in-out hover:bg-accent"
    >
      <ShareIcon />
      <ButtonLabel />
    </div>
  );

  return (
    <ShareWithUsersModal
      open={open}
      setOpen={setOpen}
      component={currentFlow!}
    >
      <ActiveButton />
    </ShareWithUsersModal>
  );
};

export default ShareWithUsersButton; 