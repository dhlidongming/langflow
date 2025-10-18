import { UseQueryResult } from "@tanstack/react-query";
import { api } from "../../api";
import { getURL } from "../../helpers/constants";
import { UseRequestProcessor } from "../../services/request-processor";

interface CheckFeishuTokenResponse {
  has_token: boolean;
}

export const useCheckFeishuToken = () => {
  const { query } = UseRequestProcessor();

  const checkFeishuTokenFn = async (): Promise<CheckFeishuTokenResponse> => {
    const response = await api.get<CheckFeishuTokenResponse>(
      getURL("CHECK_FEISHU_TOKEN")
    );
    return response.data;
  };

  const queryResult: UseQueryResult<CheckFeishuTokenResponse> = query(
    ["checkFeishuToken"],
    checkFeishuTokenFn,
    {
      enabled: false, // 不自动执行，需要手动调用
      retry: false,
    }
  );

  return queryResult;
};

