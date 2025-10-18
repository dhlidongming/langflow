import { useCallback, useState } from "react";
import { APIClassType } from "@/types/api";
import { useAddComponent } from "./use-add-component";
import { useCheckFeishuToken } from "@/controllers/API/queries/auth/use-check-feishu-token";

export function useAddComponentWithAuth() {
  const addComponent = useAddComponent();
  const { refetch: checkFeishuToken } = useCheckFeishuToken();
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [pendingComponent, setPendingComponent] = useState<{
    component: APIClassType;
    type: string;
    position?: { x: number; y: number };
  } | null>(null);

  // 检查是否是飞书组件
  const isFeishuComponent = (type: string): boolean => {
    return type.toLowerCase().includes('feishu');
  };

  const addComponentWithAuth = useCallback(
    async (
      component: APIClassType,
      type: string,
      position?: { x: number; y: number },
    ) => {
      // 检查是否是飞书组件
      if (isFeishuComponent(type)) {
        try {
          const result = await checkFeishuToken();
          if (result.data?.has_token) {
            // 有token，直接添加组件
            addComponent(component, type, position);
          } else {
            // 没有token，显示授权弹窗
            setPendingComponent({ component, type, position });
            setShowAuthModal(true);
          }
        } catch (error) {
          console.error("Error checking feishu token:", error);
          // 出错时也显示授权弹窗
          setPendingComponent({ component, type, position });
          setShowAuthModal(true);
        }
      } else {
        // 非飞书组件直接添加
        addComponent(component, type, position);
      }
    },
    [addComponent, checkFeishuToken],
  );

  return {
    addComponent: addComponentWithAuth,
    showAuthModal,
    setShowAuthModal,
    pendingComponent,
    setPendingComponent,
  };
}

