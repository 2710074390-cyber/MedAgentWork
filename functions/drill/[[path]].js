/**
 * /drill/* → 本站自托管的 MedKit 刷题页（/drill-app/）。
 *
 * 2026-12-06 切换：WorkBuddy 参赛版只能从 PC 客户端分享面板重新发布，当前
 * 自动化环境无法进入其主桌面；为保证 /drill 入口能立即用上勘误后的题库，
 * 把同一套纯静态构建（medkit-web-contest）复制到本站 /drill-app/ 托管。
 * 外层入口仍是 /drill，用户书签与首页按钮无需改动。
 *
 * WorkBuddy 原分享链接仍保留，待其客户端手动「更新发布」后可与本站内容一致。
 */

// 旧 WorkBuddy 源站：仅供 keepalive.yml 解析并保活，/drill 已不再跳转到这里。
const ENTRY = "https://medkit-study-app.app.workbuddy.host/?sharecode=A3MSLC6PSQ";
const DEST = "/drill-app/";

export async function onRequest(context) {
  const { hash } = new URL(context.request.url);
  return new Response(null, {
    status: 302,
    headers: {
      location: DEST + (hash || ""),
      // 302 可缓存 5 分钟：将来切回源站时最多 5 分钟生效
      "cache-control": "public, max-age=300",
    },
  });
}
