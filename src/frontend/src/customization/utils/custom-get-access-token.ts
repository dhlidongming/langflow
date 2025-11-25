import { LANGFLOW_ACCESS_TOKEN } from "@/constants/constants";
import { Cookies } from "react-cookie";

export const customGetAccessToken = () => {
  const cookies = new Cookies();
  // 优先从localStorage读取token（用于iframe嵌入模式），如果没有则从cookie读取
  let accessToken = localStorage.getItem(LANGFLOW_ACCESS_TOKEN);
  if (!accessToken) {
    accessToken = cookies.get(LANGFLOW_ACCESS_TOKEN);
  }
  return accessToken;
};
