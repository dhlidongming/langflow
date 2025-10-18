import { Button } from "@/components/ui/button";
import BaseModal from "../baseModal";
import { useEffect, useState } from "react";
import { SSO_PROTOCOL } from "@/controllers/API/helpers/constants";

interface FeishuAuthModalProps {
  open: boolean;
  onClose: () => void;
}

export default function FeishuAuthModal({
  open,
  onClose,
}: FeishuAuthModalProps) {
  const [authWindow, setAuthWindow] = useState<Window | null>(null);
  const [isAuthorizing, setIsAuthorizing] = useState(false);
  const [authMessage, setAuthMessage] = useState<string>("");

  // 监听来自授权窗口的消息
  useEffect(() => {
    const handleMessage = (event: MessageEvent) => {
      // 验证消息来源
      if (event.origin !== window.location.origin) {
        return;
      }

      if (event.data.type === 'FEISHU_AUTH_SUCCESS') {
        console.log('Received auth success message from popup');
        setIsAuthorizing(false);
        setAuthWindow(null);
        setAuthMessage("授权成功！");
        // 延迟关闭模态框，让用户看到成功消息
        setTimeout(() => {
          setAuthMessage("");
          onClose();
        }, 1000);
      } else if (event.data.type === 'FEISHU_AUTH_FAILED') {
        console.log('Received auth failed message from popup');
        setIsAuthorizing(false);
        setAuthWindow(null);
        setAuthMessage("授权失败，请重试");
        setTimeout(() => {
          setAuthMessage("");
        }, 3000);
      }
    };

    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, [onClose]);

  // 检查授权窗口是否关闭（作为备用方案）
  useEffect(() => {
    if (authWindow && !authWindow.closed) {
      const checkWindowClosed = setInterval(() => {
        if (authWindow.closed) {
          clearInterval(checkWindowClosed);
          if (isAuthorizing) {
            // 窗口关闭但没有收到消息，可能是用户手动关闭
            setIsAuthorizing(false);
            setAuthWindow(null);
            setAuthMessage("窗口已关闭，如果授权成功请重新拖拽组件");
            setTimeout(() => {
              setAuthMessage("");
              onClose();
            }, 2000);
          }
        }
      }, 500);

      return () => clearInterval(checkWindowClosed);
    }
  }, [authWindow, isAuthorizing, onClose]);

  // 当模态框关闭时重置状态
  useEffect(() => {
    if (!open) {
      setAuthMessage("");
      setIsAuthorizing(false);
      setAuthWindow(null);
    }
  }, [open]);

  const handleAuthorize = () => {
    setIsAuthorizing(true);
    
    const SERVICE_URL = '/sso_callback';
    let authUrl = '';
    
    if (SSO_PROTOCOL === 'CAS') {
      const CAS_SERVER_URL = 'http://172.21.80.24/cas';
      authUrl = `${CAS_SERVER_URL}/login?service=${encodeURIComponent(`${window.location.protocol}//${window.location.host}${SERVICE_URL}`)}`;
    } else {
      authUrl = `https://accounts.feishu.cn/open-apis/authen/v1/authorize?client_id=cli_a7e8e191a061100c&scope=offline_access%20aily:knowledge:ask%20wiki:node:read%20docs:document.content:read%20bitable:app%20base:app:read%20aily:file:read%20aily:skill:write&redirect_uri=${encodeURIComponent(`${window.location.protocol}//${window.location.host}${SERVICE_URL}`)}`;
    }

    // 计算居中位置
    const width = 500;
    const height = 600;
    const left = window.screen.width / 2 - width / 2;
    const top = window.screen.height / 2 - height / 2;

    const newWindow = window.open(
      authUrl,
      'feishu_auth',
      `width=${width},height=${height},left=${left},top=${top},toolbar=no,menubar=no,location=no,status=no`
    );

    if (newWindow) {
      setAuthWindow(newWindow);
      newWindow.focus();
    } else {
      setIsAuthorizing(false);
      alert('无法打开授权窗口，请检查浏览器弹窗设置');
    }
  };

  return (
    <BaseModal open={open} setOpen={onClose} size="x-small">
      <BaseModal.Header description="使用飞书组件需要先进行授权">
        <span className="pr-2">飞书授权</span>
      </BaseModal.Header>
      <BaseModal.Content>
        <div className="flex flex-col gap-4">
          <p className="text-sm text-muted-foreground">
            该组件需要访问您的飞书账户，请先完成授权后再使用。
          </p>
          {isAuthorizing && !authMessage && (
            <p className="text-sm text-primary">
              授权窗口已打开，请在新窗口中完成授权...
            </p>
          )}
          {authMessage && (
            <p className={`text-sm font-medium ${
              authMessage.includes('成功') ? 'text-green-600' : 
              authMessage.includes('失败') ? 'text-red-600' : 'text-yellow-600'
            }`}>
              {authMessage}
            </p>
          )}
        </div>
      </BaseModal.Content>
      <BaseModal.Footer>
        <Button
          onClick={handleAuthorize}
          disabled={isAuthorizing}
          loading={isAuthorizing}
        >
          前往授权
        </Button>
        <Button variant="outline" onClick={onClose} disabled={isAuthorizing}>
          取消
        </Button>
      </BaseModal.Footer>
    </BaseModal>
  );
}

