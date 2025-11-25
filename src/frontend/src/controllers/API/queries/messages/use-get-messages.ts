import useFlowStore from "@/stores/flowStore";
import { useMessagesStore } from "@/stores/messagesStore";
import { keepPreviousData } from "@tanstack/react-query";
import { ColDef, ColGroupDef } from "ag-grid-community";
import { useQueryFunctionType } from "../../../../types/api";
import {
  extractColumnsFromRows,
  prepareSessionIdForAPI,
} from "../../../../utils/utils";
import { api } from "../../api";
import { getURL } from "../../helpers/constants";
import { UseRequestProcessor } from "../../services/request-processor";

interface MessagesQueryParams {
  id?: string;
  mode: "intersection" | "union";
  excludedFields?: string[];
  params?: object;
}

interface PaginationType {
  page?: number;
  size?: number;
  total?: number;
  pages?: number;
}

interface MessagesPagination extends PaginationType {
  items?: Array<object>;
}

interface MessagesResponse {
  pagination: PaginationType;
  rows: Array<object>;
  columns: Array<ColDef | ColGroupDef>;
}

export const useGetMessagesQuery: useQueryFunctionType<
  MessagesQueryParams,
  MessagesResponse
> = ({ id, mode, excludedFields, params }, options) => {
  const { query } = UseRequestProcessor();

  const getMessagesFn = async (id?: string, params = {}) => {
    const isPlaygroundPage = useFlowStore.getState().playgroundPage;
    const config = {};
    if (id) {
      config["params"] = { flow_id: id };
    }
    if (params) {
      // Process params to ensure session_id is properly encoded
      const processedParams = { ...params } as any;
      if (processedParams.session_id) {
        processedParams.session_id = prepareSessionIdForAPI(
          processedParams.session_id,
        );
      }
      config["params"] = { ...config["params"], ...processedParams };
    }
    if (!isPlaygroundPage) {
      return await api.get<any>(`${getURL("MESSAGES")}`, config);
    } else {
      return {
        data: JSON.parse(window.sessionStorage.getItem(id ?? "") || "[]"),
      };
    }
  };

  const responseFn = async () => {
    const data = await getMessagesFn(id, params);
    const pagination: PaginationType = { ...data.data };
    const rows = data.data.items ?? [];
    if (params?.['desc']){
      rows.reverse();
    }
    const columns = extractColumnsFromRows(rows, mode, excludedFields);
    if (!params?.['session_id']) {
      useMessagesStore.getState().setMessages(rows);
    }
    return { pagination: pagination, rows: rows, columns };
  };

  const queryResult = query(["useGetMessagesQuery", { id, ...params }], responseFn, {
    placeholderData: keepPreviousData,
    ...options,
  });

  return queryResult;
};
