import{d as e,a as t}from"./index-Dw7jflf1.js";/**
 * @license lucide-react v0.312.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */const a=e("Cloud",[["path",{d:"M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z",key:"p7xjir"}]]),r={async getSettings(n){return n?t.get(`/admin/settings/${n}`):t.get("/admin/settings")},async updateSettings(n,s){return t.put(`/admin/settings/${n}`,{settings:s})},async testLLMConnection(){return t.post("/admin/settings/test-llm")},async testSTTConnection(){return t.post("/admin/settings/test-stt")}};export{a as C,r as s};
//# sourceMappingURL=settings-service-CC4zxeW1.js.map
