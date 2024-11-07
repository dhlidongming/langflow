import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { useCustomNavigate } from "@/customization/hooks/use-custom-navigate";
import { track } from "@/customization/utils/analytics";
import useAddFlow from "@/hooks/flows/use-add-flow";
import { Category } from "@/types/templates/types";
import { useState } from "react";
import { useParams } from "react-router-dom";
import { newFlowModalPropsType } from "../../types/components";
import BaseModal from "../baseModal";
import GetStartedComponent from "./components/GetStartedComponent";
import { Nav } from "./components/navComponent";
import TemplateContentComponent from "./components/TemplateContentComponent";

export default function TemplatesModal({
  open,
  setOpen,
}: newFlowModalPropsType): JSX.Element {
  const [currentTab, setCurrentTab] = useState("get-started");
  const addFlow = useAddFlow();
  const navigate = useCustomNavigate();
  const { folderId } = useParams();

  // Define categories and their items
  const categories: Category[] = [
    {
      title: "模板",
      items: [
        { title: "入门", icon: "SquarePlay", id: "get-started" },
        { title: "所有模板", icon: "LayoutPanelTop", id: "all-templates" },
      ],
    },
    {
      title: "用例",
      items: [
        { title: "聊天机器人", icon: "MessagesSquare", id: "chatbots" },
        { title: "RAG", icon: "Database", id: "rag" },
        { title: "Agent", icon: "Bot", id: "agents" },
      ],
    },
  ];

  return (
    <BaseModal size="templates" open={open} setOpen={setOpen} className="p-0">
      <BaseModal.Content overflowHidden className="flex flex-col p-0">
        <div className="flex h-full">
          <div className="flex w-60 flex-col gap-4 p-6 pl-4">
            {categories.map((category, index) => (
              <div key={index} className="flex flex-col gap-2">
                <h2
                  className={`pl-2 font-semibold ${index === 0 ? "mb-3 text-lg leading-none tracking-tight text-primary" : "text-sm text-muted-foreground"}`}
                  data-testid={index === 0 ? "modal-title" : undefined}
                >
                  {category.title}
                </h2>
                <Nav
                  links={category.items}
                  currentTab={currentTab}
                  onClick={(id) => setCurrentTab(id)}
                />
              </div>
            ))}
          </div>
          <Separator className="h-auto" orientation="vertical" />
          <div className="flex flex-1 flex-col gap-8 overflow-hidden p-6">
            {currentTab === "get-started" ? (
              <GetStartedComponent />
            ) : (
              <TemplateContentComponent
                currentTab={currentTab}
                categories={categories.flatMap((category) => category.items)}
              />
            )}
            <BaseModal.Footer>
              <div className="flex w-full items-center justify-between pb-4">
                <div className="flex flex-col items-start justify-center">
                  <div className="font-semibold">从头开始</div>
                  <div className="text-sm text-muted-foreground">
                    开始一个从头建立的新项目。
                  </div>
                </div>
                <Button
                  onClick={() => {
                    addFlow().then((id) => {
                      navigate(
                        `/flow/${id}${folderId ? `/folder/${folderId}` : ""}`,
                      );
                    });
                    track("New Flow Created", { template: "Blank Flow" });
                  }}
                  size="sm"
                  data-testid="blank-flow"
                >
                  创建空白项目
                </Button>
              </div>
            </BaseModal.Footer>
          </div>
        </div>
      </BaseModal.Content>
    </BaseModal>
  );
}
