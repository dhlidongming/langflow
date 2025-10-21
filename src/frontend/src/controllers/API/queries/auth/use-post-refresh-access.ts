import { IS_AUTO_LOGIN, LANGFLOW_REFRESH_TOKEN } from "@/constants/constants";
import useAuthStore from "@/stores/authStore";
import { useMutationFunctionType } from "@/types/api";
import { Cookies } from "react-cookie";
import { api } from "../../api";
import { getURL } from "../../helpers/constants";
import { UseRequestProcessor } from "../../services/request-processor";
import {useLogout} from "@queries/auth/use-post-logout";
interface IRefreshAccessToken {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export const useRefreshAccessToken: useMutationFunctionType<
  undefined,
  undefined | void,
  IRefreshAccessToken
> = (options?) => {
  const { mutate } = UseRequestProcessor();
  const { mutate: mutationLogout } = useLogout();
  const cookies = new Cookies();
  const autoLogin = useAuthStore((state) => state.autoLogin);

  async function refreshAccess(): Promise<IRefreshAccessToken> {
    try {
      // 优先从localStorage获取refresh_token（用于iframe嵌入模式），如果没有则从cookie获取
      let refreshToken = localStorage.getItem(LANGFLOW_REFRESH_TOKEN);
      if (!refreshToken) {
        refreshToken = cookies.get(LANGFLOW_REFRESH_TOKEN);
      }
      // 将refresh_token放入请求体中发送，后端会优先使用请求体中的token
      const res = await api.post<IRefreshAccessToken>(
        `${getURL("REFRESH")}`,
        { refresh_token: refreshToken }
      );
      // 同时保存到localStorage和cookie，确保两种模式都能正常工作
      if (res.data.refresh_token) {
        localStorage.setItem(LANGFLOW_REFRESH_TOKEN, res.data.refresh_token);
        cookies.set(LANGFLOW_REFRESH_TOKEN, res.data.refresh_token, {path: "/"});
      }

      return res.data;
    } catch (error) {
      localStorage.removeItem(LANGFLOW_REFRESH_TOKEN);
      cookies.remove(LANGFLOW_REFRESH_TOKEN, { path: "/" });
      mutationLogout();
      return Promise.reject(error);
    }
  }

  const mutation = mutate(["useRefreshAccessToken"], refreshAccess, {
    ...options,
    retry: IS_AUTO_LOGIN || autoLogin ? 0 : 2,
  });

  return mutation;
};
