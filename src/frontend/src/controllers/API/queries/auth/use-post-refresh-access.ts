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
      const res = await api.post<IRefreshAccessToken>(`${getURL("REFRESH")}`);
      cookies.set(LANGFLOW_REFRESH_TOKEN, res.data.refresh_token, {path: "/"});

      return res.data;
    } catch (error) {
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
