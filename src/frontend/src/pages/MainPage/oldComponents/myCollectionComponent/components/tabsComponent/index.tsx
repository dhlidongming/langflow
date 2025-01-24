import { useCustomNavigate } from "@/customization/hooks/use-custom-navigate";
import { useCallback } from "react";

type TabsSearchComponentProps = {
  tabsOptions: string[];
  setActiveTab: (tab: string) => void;
  loading: boolean;
  tabActive: string;
};

const TabsSearchComponent = ({
  tabsOptions,
  setActiveTab,
  loading,
  tabActive,
}: TabsSearchComponentProps) => {
  const navigate = useCustomNavigate();

  const changeLocation = useCallback(
    (tabOption: string) => {
      const location = window.location.pathname;
      let newLocation = "";
      switch (tabOption) {
        case "工作流":
          newLocation = location.replace(/.*\/(?:all|components)/, "/flows");
          break;
        case "组件":
          newLocation = location.replace(/.*\/(?:flows|all)/, "/components");
          break;
        default:
          newLocation = location.replace(/.*\/(?:flows|components)/, "/all");
          break;
      }
      navigate(newLocation);
      setActiveTab(tabOption);
    },
    [navigate, setActiveTab],
  );

  return (
    <>
      <div className="ml-4 flex w-full gap-2  mt-10  ">
        {tabsOptions.map((tabOption, index) => (
          <button
            key={index}
            data-testid={`${tabOption}-button-store`}
            disabled={loading}
            onClick={() => changeLocation(tabOption)}
            className={
              (tabActive === tabOption
                ? " p-2 text-indigo-500 hover:text-indigo-300 bg-indigo-100/40  rounded-lg dark:text-primary"
                : "p-2 text-muted-foreground hover:text-indigo-300 hover:bg-indigo-100/30 rounded-lg") +
              (loading ? " cursor-not-allowed" : "")
            }
          >
            {tabOption}
          </button>
        ))}
      </div>
    </>
  );
};

export default TabsSearchComponent;
