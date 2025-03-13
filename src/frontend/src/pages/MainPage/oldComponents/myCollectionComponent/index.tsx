import { useGetFolderQuery } from "@/controllers/API/queries/folders/use-get-folder";
import useDeleteFlow from "@/hooks/flows/use-delete-flow";
import { useFolderStore } from "@/stores/foldersStore";
import { useIsFetching, useIsMutating } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { useLocation, useParams } from "react-router-dom";
import ComponentsComponent from "../componentsComponent";
import HeaderTabsSearchComponent from "./components/headerTabsSearchComponent";

type MyCollectionComponentProps = {
  type: string;
};

const MyCollectionComponent = ({ type }: MyCollectionComponentProps) => {
  const { folderId } = useParams();
  const location = useLocation();
  const myCollectionId = useFolderStore((state) => state.myCollectionId);

  const [pageIndex, setPageIndex] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [filter, setFilter] = useState<string>(() => {
    if (location.pathname.includes("components")) return "组件";
    if (location.pathname.includes("flows")) return "工作流";
    return "全部";
  });
  const [search, setSearch] = useState<string>("");

  const { data: folderData, isFetching } = useGetFolderQuery({
    id: folderId ?? myCollectionId!,
    page: pageIndex,
    size: pageSize,
    is_component: filter === "组件",
    is_flow: filter === "工作流",
    search: search,
  });

  const data = {
    flows: folderData?.flows?.items ?? [],
    name: folderData?.folder?.name ?? "",
    description: folderData?.folder?.description ?? "",
    parent_id: folderData?.folder?.parent_id ?? "",
    components: folderData?.folder?.components ?? [],
    pagination: {
      page: folderData?.flows?.page ?? 1,
      size: folderData?.flows?.size ?? 10,
      total: folderData?.flows?.total ?? 0,
      pages: folderData?.flows?.pages ?? 0,
    },
  };

  const isLoadingFolders = !!useIsFetching({
    queryKey: ["useGetFolders"],
    exact: false,
  });

  const { deleteFlow, isDeleting } = useDeleteFlow();

  const isAddingFlow = !!useIsMutating({
    mutationKey: ["usePostAddFlow"],
    exact: true,
  });

  const handlePageChange = useCallback(
    (newPageIndex: number, newPageSize: number) => {
      setPageIndex(newPageIndex);
      setPageSize(newPageSize);
    },
    [],
  );

  const onChangeTab = useCallback((newFilter: string) => {
    setFilter(newFilter);
    setPageIndex(1);
  }, []);

  const onSearch = useCallback((newSearch: string) => {
    setSearch(newSearch);
    setPageIndex(1);
  }, []);

  return (
    <>
      <div className="">
      <HeaderTabsSearchComponent
        loading={isFetching || isLoadingFolders || isDeleting || isAddingFlow}
        onChangeTab={onChangeTab}
        onSearch={onSearch}
        activeTab={filter}
      />
      </div>
      <div className="w-full h-40 "></div>
        <div className=" flex h-4/5  flex-col px-8 	">
        <ComponentsComponent
          type={type}
          currentFolder={data.flows}
          pagination={data.pagination}
          deleteFlow={deleteFlow}
          isLoading={
            isFetching || isLoadingFolders || isDeleting || isAddingFlow
          }
          onPaginate={handlePageChange}
        />
      </div>
    </>
  );
};

export default MyCollectionComponent;
