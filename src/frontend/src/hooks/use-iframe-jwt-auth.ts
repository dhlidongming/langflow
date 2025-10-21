import {DHGATE_PORTAL_AUTH_TOKEN, LANGFLOW_ACCESS_TOKEN, LANGFLOW_REFRESH_TOKEN} from "@/constants/constants";
import { AuthContext } from "@/contexts/authContext";
import { useJwtLogin } from "@/controllers/API/queries/auth";
import { useContext, useEffect, useRef } from "react";

/**
 * 用于处理iframe嵌入模式的JWT认证
 * 检测URL参数中的auth_token，验证后存储到localStorage
 */
export function useIframeJwtAuth() {
  const { login, setUserData } = useContext(AuthContext);
  const { mutate: mutateJwtLogin } = useJwtLogin();
  const hasProcessedToken = useRef(false);

  useEffect(() => {
    // 只处理一次
    if (hasProcessedToken.current) {
      return;
    }

    // 从URL参数中获取auth_token
    const urlParams = new URLSearchParams(window.location.search);
    const authToken = urlParams.get("auth_token");

    if (authToken) {
      hasProcessedToken.current = true;

      // 将token存储到localStorage
      localStorage.setItem(DHGATE_PORTAL_AUTH_TOKEN, authToken);

      // 调用JWT登录端点验证token
      mutateJwtLogin(
        { auth_token: authToken },
        {
          onSuccess: (data) => {
            // 登录成功，设置token和用户数据
            if (data.data.refresh_token) {
              localStorage.setItem(LANGFLOW_REFRESH_TOKEN, data.data.refresh_token);
            }
            if (data.data.access_token) {
              // 更新localStorage中的access_token
              localStorage.setItem(LANGFLOW_ACCESS_TOKEN, data.data.access_token);
              
              // 调用login函数，传入access_token和refresh_token
              login(data.data.access_token, "false", data.data.refresh_token);
            }
          },
          onError: (error) => {
            console.error("JWT login failed:", error);
            // 清除localStorage中的无效token
            localStorage.removeItem(LANGFLOW_ACCESS_TOKEN);
            localStorage.removeItem(LANGFLOW_REFRESH_TOKEN);
          },
        }
      );
    }
  }, [login, mutateJwtLogin, setUserData]);
}


