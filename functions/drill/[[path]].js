/**
 * /drill/* → WorkBuddy 源站刷题应用（medkit-web-contest，有后端、有账号）。
 *
 * 2026-10-29：入口从自建 FastAPI 版切到参赛版（纯前端 + WorkBuddy 账号服务）。
 * 2026-12-06：当时自动化环境发布不了源站，把同一套静态构建复制到本站 /drill-app/
 *             托管，/drill 改跳本地副本。
 * 2026-12-10：回切源站。理由是那份副本**没有后端**：
 *               - 同源没有 /api/*，Cloudflare Pages 对 POST 直接 405（空 body）
 *                 → 前端只能报「登录失败 HTTP 405」，账号完全不可用；
 *               - 副本停在 17 库 3045 题，之后新增的题库（妇产科学 400 题等）一点没有。
 *             现在源站可以正常发布（workbuddy_sites_deploy），不再需要副本兜底。
 *             /drill-app/ 保留一页跳板（drill-app/index.html），旧书签也能转到源站。
 *
 * 为什么是 302 而不是本站渲染：源站域名会种 __wb_rsc cookie（30 天，HttpOnly），
 * 之后页面里的相对请求（js / css / data）靠它放行；本站只负责把地址换过去。
 * ⚠️ 本站 sw.js 已把 /drill、/drill/* 列入放行名单（不拦导航），否则 SW 会把 302
 * 跟随掉、页面 URL 留在 /drill、/api/* 全打回本站 —— 2026-10-20 踩过这个坑。
 * 改这个常量前先看 drill-app/index.html 的跳板是否同步（tests/test_site_drill_entry.py 会拦）。
 */

const ENTRY = "https://medkit-study-app.app.workbuddy.host/?sharecode=A3MSLC6PSQ";

export async function onRequest(context) {
  const { hash } = new URL(context.request.url);
  return new Response(null, {
    status: 302,
    headers: {
      location: ENTRY + (hash || ""),
      // 302 可缓存 5 分钟：源站域名/分享码变更时最多 5 分钟生效
      "cache-control": "public, max-age=300",
    },
  });
}
