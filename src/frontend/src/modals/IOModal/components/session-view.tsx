import Loading from "@/components/ui/loading";
import {
  useDeleteMessages, useGetMessagesQuery,
  useUpdateMessage,
} from "@/controllers/API/queries/messages";
import { useIsFetching } from "@tanstack/react-query";
import {ColDef, ColGroupDef, NewValueParams, SelectionChangedEvent} from "ag-grid-community";
import cloneDeep from "lodash/cloneDeep";
import { useCallback, useEffect, useMemo, useState } from "react";
import TableComponent from "../../../components/core/parameterRenderComponent/components/tableComponent";
import useAlertStore from "../../../stores/alertStore";
import { useMessagesStore } from "../../../stores/messagesStore";
import { extractColumnsFromRows, messagesSorter } from "../../../utils/utils";
import PaginatorComponent from "@/components/common/paginatorComponent";


export default function SessionView({
  session,
  id,
}: {
  session?: string;
  id?: string;
}) {
  const setErrorData = useAlertStore((state) => state.setErrorData);
  const setSuccessData = useAlertStore((state) => state.setSuccessData);
  const updateMessage = useMessagesStore((state) => state.updateMessage);
  const deleteMessagesStore = useMessagesStore((state) => state.removeMessages);
  const [pageIndex, setPageIndex] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [columns, setColumns] = useState<Array<ColDef | ColGroupDef>>([]);
  const [rows, setRows] = useState<any>([]);
  const { data, isFetching, refetch } = useGetMessagesQuery({
        id: id,
        params: {
          page: pageIndex,
          size: pageSize,
          session_id: encodeURIComponent(session ?? "")
        },
        mode: "intersection",
      },
  )

  useEffect(() => {
    if (data) {
      const { columns, rows } = data;
      setColumns(columns.map((col) => ({ ...col, editable: true })));
      setRows(rows);
    }
  }, [data]);

  const handlePageChange = useCallback((newPageIndex, newPageSize) => {
    if (newPageIndex !== pageIndex || newPageSize !== pageSize) {
      setPageIndex(newPageIndex);
      setPageSize(newPageSize);
    }
  }, [pageIndex, pageSize]); // 首次渲染和依赖项变化时会创建。如果依赖项为空，后续不会重新创建，因此内部的pageIndex/pageSize不会变化，导致无法翻回第1页

  const [selectedRows, setSelectedRows] = useState<string[]>([]);

  const { mutate: deleteMessages } = useDeleteMessages({
    onSuccess: () => {
      deleteMessagesStore(selectedRows);
      setSelectedRows([]);
      setSuccessData({
        title: "消息删除成功。",
      });
    },
    onError: () => {
      setErrorData({
        title: "删除消息时出错。",
      });
    },
  });

  const { mutate: updateMessageMutation } = useUpdateMessage();

  function handleUpdateMessage(event: NewValueParams<any, string>) {
    const newValue = event.newValue;
    const field = event.column.getColId();
    const row = cloneDeep(event.data);
    const data = {
      ...row,
      [field]: newValue,
    };
    updateMessageMutation(
      { message: data },
      {
        onSuccess: () => {
          updateMessage(data);
          // Set success message
          setSuccessData({
            title: "消息更新成功。",
          });
        },
        onError: () => {
          setErrorData({
            title: "更新消息时出错。",
          });
          event.data[field] = event.oldValue;
          event.api.refreshCells();
        },
      },
    );
  }

  function handleRemoveMessages() {
    deleteMessages({ ids: selectedRows });
  }

  return isFetching ? (
    <div className="flex h-full w-full items-center justify-center align-middle">
      <Loading></Loading>
    </div>
  ) : (
    <div className="flex h-full w-full flex-col">
      <div className="flex-grow overflow-auto">
    <TableComponent
      key={"sessionView"}
      onDelete={handleRemoveMessages}
      readOnlyEdit
      editable={[
        { field: "text", onUpdate: handleUpdateMessage, editableCell: false },
      ]}
      overlayNoRowsTemplate="无可用数据"
      onSelectionChanged={(event: SelectionChangedEvent) => {
        setSelectedRows(event.api.getSelectedRows().map((row) => row.id));
      }}
      rowSelection="multiple"
      suppressRowClickSelection={true}
      pagination={false}
      columnDefs={columns.sort(messagesSorter)}
      rowData={rows}
    />
      </div>
      {!isFetching && (data?.pagination.total ?? 0) >= 10 && (
        <div className="flex-shrink-0 justify-end px-3 py-4">
          <PaginatorComponent
            pageIndex={data?.pagination.page ?? 1}
            pageSize={data?.pagination.size ?? pageSize}
            rowsCount={[12, 24, 48, 96]}
            totalRowsCount={data?.pagination.total ?? 0}
            paginate={handlePageChange}
            pages={data?.pagination.pages}
          />
        </div>
      )}
    </div>
  );
}
