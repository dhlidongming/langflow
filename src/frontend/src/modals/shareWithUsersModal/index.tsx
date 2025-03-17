import { useEffect, useState, ReactNode, useContext, useRef } from "react";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "../../components/ui/table";
import { Button } from "../../components/ui/button";
import { CheckBoxDiv } from "../../components/ui/checkbox";
import IconComponent from "../../components/common/genericIconComponent";
import ShadTooltip from "../../components/common/shadTooltipComponent";
import LoadingComponent from "../../components/common/loadingComponent";
import { useGetUsers } from "@/controllers/API/queries/auth";
import useAlertStore from "../../stores/alertStore";
import useFlowStore from "../../stores/flowStore";
import { FlowType } from "../../types/flow";
import BaseModal from "../baseModal";
import { Users } from "../../types/api";
import { Separator } from "../../components/ui/separator";
import { AuthContext } from "../../contexts/authContext";
import { getFlowShares, shareFlowWithUser, deleteFlowShare } from "../../controllers/API";
import PaginatorComponent from "../../components/common/paginatorComponent";
import { PAGINATION_PAGE, PAGINATION_SIZE } from "../../constants/constants";

// 权限类型定义
type PermissionType = 'canRead' | 'canEdit';
type PermissionValue = "read" | "edit" | null;
type UserPermissions = {[key: string]: {canRead: boolean, canEdit: boolean}};
type ShareRecord = {
  id: string;
  user_id: string;
  permission: "read" | "edit";
};

export default function ShareWithUsersModal({
  component,
  children,
  open,
  setOpen,
  disabled,
}: {
  children?: ReactNode;
  component: FlowType;
  open?: boolean;
  setOpen?: (open: boolean) => void;
  disabled?: boolean;
}): JSX.Element {
  const [internalOpen, internalSetOpen] =
    setOpen !== undefined && open !== undefined
      ? [open, setOpen]
      : useState(children ? false : true);
  
  // 使用useRef保存所有用户的权限状态，避免分页时丢失
  const allUserPermissionsRef = useRef<UserPermissions>({});
  // 当前页面显示的用户权限
  const [userPermissions, setUserPermissions] = useState<UserPermissions>({});
  const [userList, setUserList] = useState<Users[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingShares, setIsLoadingShares] = useState(false);
  const [existingShares, setExistingShares] = useState<ShareRecord[]>([]);
  const [processingUserId, setProcessingUserId] = useState<string | null>(null);
  
  // 分页状态
  const [pageSize, setPageSize] = useState(100);
  const [pageIndex, setPageIndex] = useState(1);
  const [totalUsersCount, setTotalUsersCount] = useState(0);
  
  const setSuccessData = useAlertStore((state) => state.setSuccessData);
  const setErrorData = useAlertStore((state) => state.setErrorData);
  
  const { mutate: mutateGetUsers } = useGetUsers({});
  const { userData } = useContext(AuthContext);

  // 初始化数据
  useEffect(() => {
    if (internalOpen) {
      if (component?.id) {
        // 先获取分享记录，再获取用户列表
        getFlowSharesData(component.id).then(() => {
          getUsers();
        });
      }
    }
  }, [internalOpen, component?.id]);

  // 当用户列表变化时，更新当前页面的权限显示
  useEffect(() => {
    if (userList.length > 0) {
      updateCurrentPagePermissions();
    }
  }, [userList]);

  // 获取工作流分享数据
  async function getFlowSharesData(flowId: string) {
    try {
      setIsLoadingShares(true);
      const response = await getFlowShares(flowId);
      const shares = response.shares || [];
      setExistingShares(shares);
      
      // 更新权限状态
      updatePermissionsFromShares(shares);
      setIsLoadingShares(false);
      return shares;
    } catch (error: any) {
      setErrorData({
        title: "获取工作流分享情况失败",
        list: [error.message || "未知错误"],
      });
      setIsLoadingShares(false);
      return [];
    }
  }

  // 根据分享记录更新权限状态
  function updatePermissionsFromShares(shares: ShareRecord[]) {
    // 首先重置全局权限引用
    const newAllPermissions: UserPermissions = {};
    
    // 根据分享记录更新权限
    shares.forEach(share => {
      newAllPermissions[share.user_id] = {
        canRead: share.permission === "read" || share.permission === "edit",
        canEdit: share.permission === "edit"
      };
    });
    
    // 更新全局引用
    allUserPermissionsRef.current = newAllPermissions;
  }
  
  // 更新当前页面用户的权限显示
  function updateCurrentPagePermissions() {
    if (userList.length === 0) return;
    
    const currentPagePermissions: UserPermissions = {};
    
    // 为当前页面的用户设置权限
    userList.forEach(user => {
      currentPagePermissions[user.id] = 
        allUserPermissionsRef.current[user.id] || 
        {canRead: false, canEdit: false};
    });
    
    setUserPermissions(currentPagePermissions);
  }

  // 获取用户列表
  function getUsers() {
    setIsLoading(true);
    mutateGetUsers(
      { 
        skip: pageSize * (pageIndex - 1),
        limit: pageSize 
      },
      {
        onSuccess: (users) => {
          // 设置总用户数
          setTotalUsersCount(users["total_count"]);
          
          // 过滤掉当前登录用户
          const filteredUsers = users["users"].filter(
            user => user.id !== userData?.id
          ).filter(
            user => user.username !== "admin"
          );
          
          setUserList(filteredUsers);
          setIsLoading(false);
        },
        onError: (error) => {
          setErrorData({
            title: "获取用户列表失败",
            list: [error["response"]?.["data"]?.["detail"] || "未知错误"],
          });
          setIsLoading(false);
        },
      },
    );
  }

  // 处理分页变化
  function handleChangePagination(pageIdx: number, pageSz: number) {
    setPageSize(pageSz);
    setPageIndex(pageIdx);
    
    // 重新获取用户数据
    setIsLoading(true);
    mutateGetUsers(
      {
        skip: pageSz * (pageIdx - 1),
        limit: pageSz,
      },
      {
        onSuccess: (users) => {
          setTotalUsersCount(users["total_count"]);
          
          // 过滤掉当前登录用户
          const filteredUsers = users["users"].filter(
            user => user.id !== userData?.id
          );
          
          setUserList(filteredUsers);
          setIsLoading(false);
        },
        onError: (error) => {
          setErrorData({
            title: "获取用户列表失败",
            list: [error["response"]?.["data"]?.["detail"] || "未知错误"],
          });
          setIsLoading(false);
        },
      },
    );
  }

  // 计算新的权限值
  function calculateNewPermission(userId: string, permissionType: PermissionType, newValue: boolean): PermissionValue {
    if (permissionType === 'canEdit') {
      return newValue ? "edit" : "read";
    } else { // canRead
      if (newValue) {
        return userPermissions[userId]?.canEdit ? "edit" : "read";
      } else {
        return null; // 禁用读权限时同时禁用所有权限
      }
    }
  }

  // 更新本地权限状态
  function updateLocalPermissions(userId: string, permission: PermissionValue) {
    // 更新全局权限引用
    const newAllPermissions = {...allUserPermissionsRef.current};
    
    if (permission === null) {
      // 如果权限为null，则删除该用户的权限记录
      delete newAllPermissions[userId];
    } else {
      newAllPermissions[userId] = {
        canRead: permission === "read" || permission === "edit",
        canEdit: permission === "edit"
      };
    }
    
    allUserPermissionsRef.current = newAllPermissions;
    
    // 更新当前页面显示
    setUserPermissions(prev => {
      const newPermissions = {...prev};
      
      if (permission === null) {
        newPermissions[userId] = {canRead: false, canEdit: false};
      } else {
        newPermissions[userId] = {
          canRead: permission === "read" || permission === "edit",
          canEdit: permission === "edit"
        };
      }
      
      return newPermissions;
    });
  }

  // 处理权限变更
  async function handlePermissionChange(userId: string, permissionType: PermissionType, newValue: boolean) {
    if (!component?.id) {
      setErrorData({ title: "工作流ID不存在" });
      return;
    }
    
    try {
      setProcessingUserId(userId);
      
      // 计算新的权限状态
      const newPermission = calculateNewPermission(userId, permissionType, newValue);
      
      // 查找现有的分享记录
      const existingShare = existingShares.find(share => share.user_id === userId);
      const username = userList.find(u => u.id === userId)?.username || userId;
      
      if (newPermission === null) {
        // 删除分享记录
        if (existingShare) {
          await deleteFlowShare(existingShare.id);
          setExistingShares(prev => prev.filter(share => share.user_id !== userId));
          updateLocalPermissions(userId, null);
          setSuccessData({ title: `已移除对用户 ${username} 的分享` });
        }
      } else {
        // 创建或更新分享记录
        await shareFlowWithUser(component.id, userId, newPermission);
        
        // 获取最新的分享记录
        const response = await getFlowShares(component.id);
        setExistingShares(response.shares || []);
        
        // 更新本地状态
        updateLocalPermissions(userId, newPermission);
        
        setSuccessData({
          title: `已${existingShare ? '更新' : '添加'}对用户 ${username} 的分享权限`
        });
      }
    } catch (error: any) {
      setErrorData({
        title: "更新分享权限失败",
        list: [error.message || "未知错误"],
      });
      
      // 发生错误时，重新获取分享记录以恢复正确状态
      if (component?.id) {
        await getFlowSharesData(component.id);
        updateCurrentPagePermissions();
      }
    } finally {
      setProcessingUserId(null);
    }
  }

  // 处理复选框点击
  function handleCheckboxClick(userId: string, permissionType: PermissionType) {
    // 如果正在处理，则不响应点击
    if (processingUserId === userId) return;
    
    // 获取当前权限状态并计算新值
    const currentValue = userPermissions[userId]?.[permissionType] || false;
    const newValue = !currentValue;
    
    // 立即更新UI
    setUserPermissions(prev => {
      const newPermissions = {...prev};
      
      if (permissionType === 'canEdit') {
        newPermissions[userId] = {
          canRead: true, // 编辑权限总是需要读权限
          canEdit: newValue
        };
      } else { // canRead
        newPermissions[userId] = {
          canRead: newValue,
          canEdit: newValue ? prev[userId]?.canEdit || false : false // 如果禁用读权限，则同时禁用编辑权限
        };
      }
      
      return newPermissions;
    });
    
    // 同时更新全局权限引用
    const newAllPermissions = {...allUserPermissionsRef.current};
    if (permissionType === 'canEdit') {
      newAllPermissions[userId] = {
        canRead: true,
        canEdit: newValue
      };
    } else { // canRead
      if (newValue) {
        newAllPermissions[userId] = {
          canRead: true,
          canEdit: allUserPermissionsRef.current[userId]?.canEdit || false
        };
      } else {
        // 如果禁用读权限，则删除该用户的权限记录
        delete newAllPermissions[userId];
      }
    }
    allUserPermissionsRef.current = newAllPermissions;
    
    // 执行API调用
    handlePermissionChange(userId, permissionType, newValue);
  }

  // 渲染用户权限复选框
  function renderCheckbox(user: Users, permissionType: PermissionType) {
    const isProcessing = processingUserId === user.id;
    const isChecked = userPermissions[user.id]?.[permissionType] || false;
    
    return (
      <div 
        className={`flex justify-center ${isProcessing ? 'opacity-50' : 'cursor-pointer'}`}
        onClick={() => handleCheckboxClick(user.id, permissionType)}
      >
        <CheckBoxDiv 
          checked={isChecked} 
          className={isProcessing ? "opacity-50" : ""}
        />
      </div>
    );
  }

  return (
    <BaseModal
      open={internalOpen}
      setOpen={internalSetOpen}
      size="large"
      disable={disabled}
    >
      <BaseModal.Trigger>{children}</BaseModal.Trigger>
      <BaseModal.Header description="选择要分享工作流的用户及其权限">
        <span className="pr-2">分享工作流</span>
        <IconComponent name="Share2" className="h-6 w-6" />
      </BaseModal.Header>
      <BaseModal.Content>
        <div className="flex h-full w-full flex-col gap-4">
          {/* 工作流信息部分 */}
          <div className="rounded-md border p-4 bg-muted/30">
            <h3 className="text-lg font-medium mb-2">工作流信息</h3>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <p className="text-sm font-medium text-muted-foreground">ID</p>
                <p className="text-sm truncate">{component?.id || "无ID"}</p>
              </div>
              <div>
                <p className="text-sm font-medium text-muted-foreground">名称</p>
                <p className="text-sm truncate">{component?.name || "无名称"}</p>
              </div>
              <div className="col-span-2">
                <p className="text-sm font-medium text-muted-foreground">描述</p>
                <p className="text-sm truncate">{component?.description || "无描述"}</p>
              </div>
              <div className="col-span-2">
                <p className="text-sm font-medium text-muted-foreground">端点名称</p>
                <p className="text-sm truncate">{component?.endpoint_name || "无端点名称"}</p>
              </div>
            </div>
          </div>
          
          <Separator />
          
          {/* 用户列表部分 */}
          {isLoading || isLoadingShares ? (
            <div className="flex h-full w-full items-center justify-center">
              <LoadingComponent remSize={12} />
            </div>
          ) : userList.length === 0 ? (
            <div className="m-4 flex items-center justify-between text-sm">
              没有可用的用户。
            </div>
          ) : (
            <div className="flex flex-col">
              <div className="m-4 h-fit max-h-[400px] overflow-x-hidden overflow-y-scroll rounded-md border-2 bg-background custom-scroll">
                <Table className="table-fixed outline-1">
                  <TableHeader className="table-fixed bg-muted outline-1">
                    <TableRow>
                      <TableHead className="h-10">用户名</TableHead>
                      <TableHead className="h-10">ID</TableHead>
                      <TableHead className="h-10 w-[100px] text-center">可读</TableHead>
                      <TableHead className="h-10 w-[100px] text-center">可编辑</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {userList.map((user, index) => (
                      <TableRow key={user.id}>
                        <TableCell className="truncate py-2">
                          <ShadTooltip content={user.username}>
                            <span className="cursor-default">{user.username}</span>
                          </ShadTooltip>
                        </TableCell>
                        <TableCell className="truncate py-2 font-medium">
                          <ShadTooltip content={user.id}>
                            <span className="cursor-default">{user.id}</span>
                          </ShadTooltip>
                        </TableCell>
                        <TableCell className="relative truncate py-2 text-center">
                          {renderCheckbox(user, 'canRead')}
                        </TableCell>
                        <TableCell className="relative truncate py-2 text-center">
                          {renderCheckbox(user, 'canEdit')}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
              
              {/* 分页组件 */}
              {totalUsersCount > pageSize && (
                <PaginatorComponent
                  pageIndex={pageIndex}
                  pageSize={pageSize}
                  totalRowsCount={totalUsersCount}
                  paginate={handleChangePagination}
                />
              )}
            </div>
          )}
          <div className="flex w-full justify-end gap-2">
            <Button
              onClick={() => internalSetOpen(false)}
              variant="outline"
            >
              关闭
            </Button>
          </div>
        </div>
      </BaseModal.Content>
    </BaseModal>
  );
} 