import IconComponent from "../../../../components/common/genericIconComponent";
import ShadTooltip from "../../../../components/common/shadTooltipComponent";
import { Button } from "../../../../components/ui/button";
import { Checkbox } from "../../../../components/ui/checkbox";
import { cn } from "../../../../utils/utils";

type HeaderComponentProps = {
  handleSelectAll: (select) => void;
  handleDelete: () => void;
  handleDuplicate: () => void;
  handleExport: () => void;
  disableFunctions: boolean;
  setShouldSelectAll: (select) => void;
  shouldSelectAll: boolean;
  disabled: boolean;
};

const HeaderComponent = ({
  handleSelectAll,
  handleDelete,
  handleDuplicate,
  handleExport,
  disableFunctions,
  setShouldSelectAll,
  shouldSelectAll,
  disabled,
}: HeaderComponentProps) => {
  const handleClick = () => {
    handleSelectAll(shouldSelectAll);
    setShouldSelectAll((prevState) => !prevState);
  };

  return (
    <>
      <div
        className={cn(
          "flex w-full items-center justify-between gap-4",
          disabled ? "pointer-events-none opacity-50" : "",
        )}
      >
        <div className="flex items-center justify-self-start">
          <a onClick={handleClick} className="cursor-pointer text-sm">
            <div className="flex items-center space-x-2">
              <Checkbox checked={!shouldSelectAll} id="terms" />
              <span className="label text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70">
                {shouldSelectAll ? "全选" : "取消全选"}
              </span>
            </div>
          </a>
        </div>
        <div className="flex items-center gap-2">
          <div>
            <ShadTooltip
              content={
                disableFunctions ? (
                  <span>选择工作流/组件以导出</span>
                ) : (
                  <span>导出选定的工作流/组件</span>
                )
              }
            >
              <Button
                unstyled
                onClick={handleExport}
                disabled={disableFunctions}
              >
                <IconComponent
                  name="FileDown"
                  className={cn("h-5 w-5 text-primary transition-all")}
                />
              </Button>
            </ShadTooltip>
          </div>
          <div>
            <ShadTooltip
              content={
                disableFunctions ? (
                  <span>选择工作流/组件以复制</span>
                ) : (
                  <span>复制选定的工作流/组件</span>
                )
              }
            >
              <Button
                unstyled
                onClick={handleDuplicate}
                disabled={disableFunctions}
              >
                <IconComponent
                  name="Copy"
                  className={cn("h-5 w-5 text-primary transition-all")}
                />
              </Button>
            </ShadTooltip>
          </div>
          <div>
            <ShadTooltip
              content={
                disableFunctions ? (
                  <span>选择工作流/组件以删除</span>
                ) : (
                  <span>删除选定的工作流/组件</span>
                )
              }
            >
              <Button
                unstyled
                onClick={handleDelete}
                disabled={disableFunctions}
              >
                <IconComponent
                  name="Trash2"
                  className={cn(
                    "h-5 w-5 text-primary transition-all",
                    disableFunctions ? "" : "hover:text-status-red",
                  )}
                />
              </Button>
            </ShadTooltip>
          </div>
        </div>
      </div>
    </>
  );
};
export default HeaderComponent;
