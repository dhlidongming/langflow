import React, {useEffect} from 'react';
import {useLocation, useNavigate} from 'react-router-dom';
import {AuthContext} from "../../contexts/authContext";
import {useContext, useState} from "react";
import {useRefreshAccessToken} from "@queries/auth";
import {api} from "@/controllers/API/api";
import {getURL, SSO_PROTOCOL} from "@/controllers/API/helpers/constants";


// const CAS_SERVER_URL = 'https://sso.eos.dhgate.com/cas';
// const CAS_SERVER_URL = 'http://127.0.0.1:8000/cas/dhgate/application_python_example';
const CAS_SERVER_URL = 'http://172.21.80.24/cas';
const SERVICE_URL = '/sso_callback';

export function SSOLogin() {
    const {login} = useContext(AuthContext);
    const location = useLocation();
    const navigate = useNavigate();

    useEffect(() => {
        const urlParams = new URLSearchParams(location.search);
        const authToken = urlParams.get('auth_token');
        
        // 检查是否为JWT token登录（iframe嵌入场景）
        if (authToken) {
            // JWT token登录流程
            console.log('Detected auth_token, attempting JWT login...');
            api.post(`${getURL("JWT_LOGIN")}?auth_token=${authToken}`).then(res => res.data).then((res) => {
                if (res.status === 'ok') {
                    console.log('JWT Login success');
                    login(res.data.access_token, "login", res.data.refresh_token);
                    
                    // 检查是否在弹出窗口中（由 window.open 打开）
                    if (window.opener && !window.opener.closed) {
                        console.log('Auth completed in popup window, notifying parent and closing...');
                        // 通知父窗口授权完成
                        window.opener.postMessage({ type: 'JWT_AUTH_SUCCESS' }, window.location.origin);
                        // 关闭弹出窗口
                        window.close();
                    } else {
                        // 正常登录流程，导航到主页
                        navigate("/all");
                    }
                } else {
                    // 授权失败
                    console.error('JWT Login failed:', res);
                    if (window.opener && !window.opener.closed) {
                        // 通知父窗口授权失败
                        window.opener.postMessage({ type: 'JWT_AUTH_FAILED' }, window.location.origin);
                        window.close();
                    } else {
                        navigate('/login');
                    }
                }
            }).catch((error) => {
                console.error('JWT Auth error:', error);
                if (window.opener && !window.opener.closed) {
                    window.opener.postMessage({ type: 'JWT_AUTH_FAILED' }, window.location.origin);
                    window.close();
                } else {
                    navigate('/login');
                }
            });
            return;
        }
        
        // 原有的SSO重定向逻辑（CAS/OAuth2）
        if(SSO_PROTOCOL === 'CAS') {
            window.location.href = `${CAS_SERVER_URL}/login?service=${encodeURIComponent(`${window.location.protocol}//${window.location.host}${SERVICE_URL}`)}`;
        } else {
            window.location.href = `https://accounts.feishu.cn/open-apis/authen/v1/authorize?client_id=cli_a7e8e191a061100c&scope=offline_access%20aily:knowledge:ask%20wiki:node:read%20docs:document.content:read%20bitable:app%20base:app:read%20aily:file:read%20aily:skill:write&redirect_uri=${encodeURIComponent(`${window.location.protocol}//${window.location.host}${SERVICE_URL}`)}`;
        }
    }, [location.search]);

    return (
        <></>
    );
}

export const SSOCallback = () => {
    const {login} = useContext(AuthContext);
    const location = useLocation();
    const navigate = useNavigate(); // 使用 useNavigate 钩子

    const sso_login = () => {
        const urlParams = new URLSearchParams(location.search);
        const ticket = (SSO_PROTOCOL === 'CAS') ? urlParams.get('ticket') : urlParams.get('code');

        if (ticket) {
            api.post(`${getURL("LOGIN")}?ticket=${ticket}&service_url=${window.location.protocol}//${window.location.host}${SERVICE_URL}`).then(res => res.data).then((res) => {
                if (res.status === 'ok') {
                    console.log('Login success');
                    login(res.data.access_token, "login", res.data.refresh_token);
                    
                    // 检查是否在弹出窗口中（由 window.open 打开）
                    if (window.opener && !window.opener.closed) {
                        console.log('Auth completed in popup window, notifying parent and closing...');
                        // 通知父窗口授权完成
                        window.opener.postMessage({ type: 'FEISHU_AUTH_SUCCESS' }, window.location.origin);
                        // 关闭弹出窗口
                        window.close();
                    } else {
                        // 正常登录流程，导航到主页
                        navigate("/all");
                    }
                } else {
                    // 授权失败
                    if (window.opener && !window.opener.closed) {
                        // 通知父窗口授权失败
                        window.opener.postMessage({ type: 'FEISHU_AUTH_FAILED' }, window.location.origin);
                        window.close();
                    } else {
                        navigate('/login');
                    }
                }
            }).catch((error) => {
                console.error('Auth error:', error);
                if (window.opener && !window.opener.closed) {
                    window.opener.postMessage({ type: 'FEISHU_AUTH_FAILED' }, window.location.origin);
                    window.close();
                } else {
                    navigate('/login');
                }
            });
        } else {
            console.log('no ticket');
        }
    };

    useEffect(() => {
        sso_login();
    }, [location.search]);

    return (
        <></>
    );
};