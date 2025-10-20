import { useMutationFunctionType } from "@/types/api";
import { UseMutationResult } from "@tanstack/react-query";
import { api } from "../../api";
import { getURL } from "../../helpers/constants";
import { UseRequestProcessor } from "../../services/request-processor";

interface JwtLoginPayload {
  auth_token: string;
}

interface JwtLoginResponse {
  data: {
    access_token: string;
    refresh_token: string;
    token_type: string;
  }
}

/**
 * 用于执行基于JWT的登录请求的自定义React Query Mutation Hook
 * 包装API请求，将auth_token发往后端以换取access_token和refresh_token等信息
 * 成功后会自动刷新相关数据
 *
 * 用法示例：
 * const { mutate } = useJwtLogin();
 * mutate({ auth_token: "xxx" }, { onSuccess, onError });
 */

export const useJwtLogin: useMutationFunctionType<
  undefined,
  JwtLoginPayload,
  JwtLoginResponse
> = (options?) => {
  const { mutate, queryClient } = UseRequestProcessor();

  async function jwtLoginFn({ auth_token }: JwtLoginPayload): Promise<JwtLoginResponse> {
    const res = await api.post<JwtLoginResponse>(
      `${getURL("JWT_LOGIN")}`,
      {
        auth_token,
      },
      {
        headers: {
          "Content-Type": "application/json",
        },
      },
    );
    return res.data;
  }

  const mutation: UseMutationResult<JwtLoginResponse, any, JwtLoginPayload> = mutate(
    ["useJwtLogin"],
    jwtLoginFn,
    {
      ...options,
      onSettled: () => {
        queryClient.refetchQueries({ queryKey: ["useGetFolders"] });
        queryClient.refetchQueries({ queryKey: ["useGetTags"] });
      },
    },
  );

  return mutation;
};


