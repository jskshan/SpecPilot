# Test_Project WinForms 操作說明

## 文件目的

這份文件說明目前階段的 SpecPilot 要如何由使用者透過前端網頁建立一筆修改規畫任務，並將任務指向 D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\Test_Project 這個 WinForms 舊式桌面專案。

本文使用的完整示例需求如下：

在 Windows Form UI 上加上一個 Test 按鈕。

## 適用範圍

本文件適用於目前階段的 SpecPilot MVP。這個版本的定位是規畫與產生修改規格文件，不是直接修改程式碼。

目前版本可以做到：

1. 由前端頁面輸入需求並建立 task。
2. 由本機 desktop agent 讀取 task。
3. 在目標 repo 中啟動 VS Code extension 掃描專案。
4. 產出 spec 文件到目標 repo 的 specs/changes/task-xxxx 目錄。
5. 在前端頁面檢視 artifact 與 task diagnostics。

目前版本尚未自動化的部分：

1. 前端尚未提供專案綁定建立頁面。
2. 若未使用 scripts\start-dev.bat，則 desktop agent 仍需手動執行一次或指定 profile 啟動。
3. 尚未自動建立 commit、branch push、GitLab merge request。
4. 尚未直接修改 Test_Project 原始碼。

## Agent Profile 模型

目前版本已將固定專案改為正式的 agent profile registry，設定檔位置如下：

config/agent-profiles.json

每個 profile 同時描述兩類資訊：

1. project binding：顯示在前端 Project 選單的專案資料。
2. runtime defaults：desktop agent 的 machine name、repo path、bridge namespace 與輪詢秒數。

這表示後續如果要再加入第二個固定專案，不需要再修改 backend 與 frontend 原始碼，只需要新增一筆 profile 設定，必要時再補一支對應的快捷 bat。

## 目標專案特性

本文件的示例專案是：

1. 路徑：D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\Test_Project
2. 類型：WinForms 舊式桌面專案
3. 解決方案：Test_Project.sln
4. 專案檔：Test_Project\Test_Project.csproj
5. 舊式設定檔：Test_Project\Properties\Settings.settings

SpecPilot 目前已支援把這種舊式桌面專案辨識為 legacy-winforms-desktop，並把 Settings.settings 這類設定檔帶進 task diagnostics 與 spec 文件。

## 使用前準備

請先確認以下條件：

1. Windows 環境可正常執行 Python 3.11、Node.js、npm、VS Code。
2. 本機已可執行 VS Code CLI。如果沒有加入 PATH，請知道 code.cmd 的完整路徑。
3. SpecPilot repo 路徑如下：
   D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\SpecPilot
4. 目標專案路徑如下：
   D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\Test_Project

## 第一次安裝

在 SpecPilot 根目錄執行：

```bat
scripts\install-deps.bat
```

這一步會完成：

1. 建立 .venv
2. 安裝 backend 依賴
3. 安裝 desktop-agent 依賴
4. 安裝 frontend 依賴
5. 安裝 vscode-extension 依賴

## 啟動系統

### 啟動 backend 與 frontend

在 SpecPilot 根目錄執行：

```bat
scripts\start-dev.bat
```

若你想明確控制 create task 後 agent 啟動的 VS Code 視窗模式，也可以用：

```bat
scripts\start-dev.bat hidden
scripts\start-dev.bat minimized
scripts\start-dev.bat normal
```

啟動後預設網址：

1. Backend: http://127.0.0.1:8000
2. Frontend: http://127.0.0.1:5173
3. Agent: 會自動以 Test_Project profile 進入輪詢模式
4. VS Code window mode: 預設為 hidden，可用 start-dev.bat 參數改成 minimized 或 normal

目前預設的 desktop-agent 已會優先使用本地 OpenAI 相容端點：

1. Base URL: http://llm.emc.com.tw:4000/v1
2. Model: gpt-oss:120b
3. Temperature: 0.7
4. Max Tokens: 1000

### Local Override File

If you do not want to keep machine-specific values only in Windows environment variables, create config\local-runtime-overrides.json from config\local-runtime-overrides.example.json.

1. Environment variables remain highest priority.
2. The local override file is used only when the matching environment variable is not set.
3. The file is ignored by git and is intended for local secrets such as SPEC_PILOT_LLM_API_KEY.

若你要讓這個 LLM 正式生效，只需要在啟動 agent 前先設定 API key：

```bat
set SPEC_PILOT_LLM_API_KEY=YOUR_API_KEY
```

若你要覆寫預設值，也可以另外指定：

```bat
set SPEC_PILOT_SPEC_GENERATOR_MODE=llm
set SPEC_PILOT_LLM_BASE_URL=http://llm.emc.com.tw:4000/v1
set SPEC_PILOT_LLM_MODEL=gpt-oss:120b
set SPEC_PILOT_LLM_TEMPERATURE=0.7
set SPEC_PILOT_LLM_MAX_TOKENS=1000
```

Example local override file:

```json
{
   "SPEC_PILOT_LLM_API_KEY": "replace-with-local-api-key",
   "SPEC_PILOT_LLM_BASE_URL": "http://llm.emc.com.tw:4000/v1",
   "SPEC_PILOT_LLM_MODEL": "gpt-oss:120b",
   "SPEC_PILOT_LLM_TEMPERATURE": 0.7,
   "SPEC_PILOT_LLM_MAX_TOKENS": 1000
}
```

目前第一版會保留 extension 的 repo 掃描，但把 spec 內容生成改由 desktop-agent 呼叫 OpenAI 相容 API。若 LLM 失敗，預設會回退到 template fallback，並把狀態寫進 task diagnostics。

如果你只想分別啟動，也可以分開執行：

```bat
scripts\run-backend.bat
scripts\run-frontend.bat
```

## 建立 Test_Project 綁定

使用目前版本時，如果 backend 是最新版本，啟動後會根據 config/agent-profiles.json 自動建立已啟用的 project binding，並顯示在前端 Project 選單中。

若你使用的是舊版 backend，或想手動補建一筆資料，也可以用 PowerShell 建立專案綁定。

在 PowerShell 執行：

```powershell
$body = @{
  name = "Test_Project WinForms Demo"
  description = "Legacy WinForms desktop sample for SpecPilot planning"
  gitlab_project_id = "test-project-winforms-demo"
  repository_url = "https://gitlab.example.com/group/test-project.git"
  default_branch = "main"
} | ConvertTo-Json

$params = @{
   Method = "Post"
   Uri = "http://127.0.0.1:8000/projects"
   ContentType = "application/json"
   Body = $body
}

Invoke-RestMethod @params
```

說明：

1. repository_url 在目前階段主要是 task 顯示與文件用的 metadata。
2. 真正要掃描哪個本機 repo，是由 desktop agent 的 SPEC_PILOT_REPO_PATH 決定。
3. 這裡使用的是 PowerShell 的 splatting 寫法，請不要使用 `\` 當作換行續接符號。

## 前端建立修改規畫任務

打開前端頁面：

http://127.0.0.1:5173

在左側 New Change Request 區塊輸入以下示例資料。

### Project

選擇：

Test_Project WinForms Demo

### Request title

輸入：

```text
Add Test button to WinForms UI
```

### Change request

輸入：

```text
請針對 D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\Test_Project 這個 WinForms 舊式桌面專案規畫修改。

目標是在主畫面 Windows Form UI 上新增一個名稱為 Test 的按鈕。

請先分析：
1. 這個按鈕應該放在哪個 Form。
2. 需要修改哪些 Form、Designer 或設定相關檔案。
3. 如果沒有自動化測試專案，應如何安排手動驗證。
4. 需要如何更新 spec 文件，讓後續實作者可以依規格實作。
```

### Target branch hint

輸入：

```text
spec/task-add-winforms-test-button
```

### 建立 task

按下：

Create task

成功後你會在中間 Task Queue 看到新 task，狀態一開始通常是 Queued。

## 執行 desktop agent

如果你是用 scripts\start-dev.bat 啟動整套系統，desktop agent 會自動在背景輪詢，不需要再手動執行 bat。

只有在下列情況才需要手動執行 desktop agent：

1. 你是分開啟動 backend 與 frontend，沒有透過 scripts\start-dev.bat
2. 你要單獨除錯 agent

建立 task 之後，若需要手動執行一次 desktop agent，讓它把前端建立的 task 帶去 Test_Project 掃描。

最簡單的做法是在 SpecPilot 根目錄開一個新的 cmd 視窗，直接執行：

```bat
scripts\run-agent-profile.bat test-project-winforms
```

這支 bat 會先選定 profile，再由 desktop-agent 從 config/agent-profiles.json 讀出 Test_Project 範例所需的預設值。

如果你想手動指定參數，也可以改用以下方式：

```bat
set SPEC_PILOT_API_BASE_URL=http://127.0.0.1:8000
set SPEC_PILOT_AGENT_PROFILE=test-project-winforms
set SPEC_PILOT_CODE_COMMAND=C:\Users\02132\AppData\Local\Programs\Microsoft VS Code\bin\code.cmd
set SPEC_PILOT_EXTENSION_DEV_PATH=D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\SpecPilot\vscode-extension
scripts\run-agent-profile.bat %SPEC_PILOT_AGENT_PROFILE%
```

說明：

1. SPEC_PILOT_AGENT_PROFILE 會決定採用哪一組固定專案設定。
2. SPEC_PILOT_EXTENSION_DEV_PATH 讓 agent 使用目前 SpecPilot repo 內的 extension source。
3. scripts\run-agent-profile.bat 內部仍然是呼叫 run-agent.bat，所以也是 one-shot 模式，跑完一次就會結束，這是正常行為。

### Reject 問題的 debug 模式

如果 task 在前端變成 Failed，或 backend log 出現 reject，但你不知道 VS Code 是否真的被喚起，可以改用：

```bat
scripts\run-agent-profile-debug.bat test-project-winforms
```

這支腳本會固定使用 one-shot 模式，並額外印出：

1. agent 實際解析後的 profile、repo path、bridge namespace。
2. VS Code CLI 的完整啟動命令列。
3. request path、result path、vscode-user-data 目錄位置。

腳本預設會在結束前停住，方便直接從視窗讀錯誤訊息；若你是從既有 terminal 執行且不想停住，可以先設定 SPEC_PILOT_DEBUG_NO_PAUSE=1。

若你原本設定的是 code.cmd，desktop-agent 現在會優先轉成同一套安裝下的 Code.exe 來開視窗，以避開 Windows 對 VS Code 安裝目錄 debug.log 的檔案鎖定問題。

目前 profile 預設也會把 SPEC_PILOT_VSCODE_WINDOW_MODE 設為 minimized，因此 create task 後 agent 雖然仍會啟動一個 VS Code workbench 來跑 extension，但它會以最小化方式啟動，避免直接跳到前景打斷操作。若你需要恢復可見視窗，可先設定 SPEC_PILOT_VSCODE_WINDOW_MODE=normal 再啟動 agent。

這樣就能快速區分是 backend 連線問題、VS Code CLI 啟動問題，還是 extension 沒有成功寫出 result file。

## 使用者在前端會看到什麼

desktop agent 執行完成後，回到前端頁面並重新整理或重新點選該 task。

### Task Queue

中間欄位的 task 狀態應變成：

ReviewPending

### 右側 Task 詳情與 Artifact Preview

在右側 panel，現在會先顯示 diagnostics 區塊，再顯示 artifact tabs。

對於 Test_Project 這個範例，預期可以看到：

1. Extension
   - 顯示 extension version，例如 0.1.2
2. Generated
   - 顯示產生時間
3. Legacy Desktop Projects
   - Test_Project/Test_Project.csproj
4. Config Types
   - settings-settings
5. Config Files
   - Test_Project/Properties/Settings.settings

這表示前端已經能知道這是一個 WinForms 舊式桌面專案，且它的設定檔屬於 Settings.settings 類型。

## 這次示例會產出哪些 spec 文件

SpecPilot 會在目標專案中產出以下文件：

```text
D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\Test_Project\specs\changes\task-xxxx\01-change-request.md
D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\Test_Project\specs\changes\task-xxxx\02-impact-analysis.md
D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\Test_Project\specs\changes\task-xxxx\03-change-spec.md
D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\Test_Project\specs\changes\task-xxxx\04-validation-checklist.md
D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\Test_Project\specs\changes\task-xxxx\05-gitlab-delivery.md
```

## 使用者應如何閱讀這些文件

### 01-change-request.md

用途：

1. 保存原始需求
2. 保存標準化後的修改摘要
3. 記錄這次 task 的專案與分支資訊

對本範例來說，使用者應確認：

1. 需求文字是否清楚描述要在 WinForms UI 新增 Test 按鈕
2. target branch 是否正確

### 02-impact-analysis.md

用途：

1. 確認 solution 與 project 是否被正確辨識
2. 確認 Desktop UI Hotspots 與設定檔是否被帶出
3. 確認沒有 test project 時的風險與手動驗證說明

對本範例來說，使用者應特別看：

1. Solution Files
   - 是否有 Test_Project.sln
2. Primary Projects
   - 是否有 Test_Project/Test_Project.csproj
3. Desktop Project Classification
   - 是否顯示 legacy-winforms-desktop
4. Desktop UI Hotspots
   - 是否列出 Form1.cs 與 Form1.Designer.cs
5. Configuration Impact
   - 是否列出 Properties/Settings.settings

### 03-change-spec.md

用途：

1. 提供實作前的規畫說明
2. 指出應優先修改哪些檔案與模組
3. 補充 WinForms 舊式桌面專案需要注意的 UI 與 designer 一致性

對本範例來說，應期待 change-spec 提醒實作者：

1. 按鈕可能需要同時修改 Form1.cs 與 Form1.Designer.cs
2. 若是事件綁定採 designer 方式，不能只改單一檔案
3. 需要安排手動 UI 驗證，而不是只依賴自動化測試

### 04-validation-checklist.md

用途：

1. 讓 reviewer 快速判斷規畫是否完整
2. 明確記錄目前是否有 test project
3. 補充 legacy desktop 專案的手動驗證需求

對本範例來說，應確認：

1. Solution files identified: yes
2. Project files identified: yes
3. Test project coverage: no, manual desktop validation may be required
4. Legacy desktop projects detected: 1
5. Legacy desktop config files detected: 1

### 05-gitlab-delivery.md

用途：

1. 當作後續 GitLab 交付草稿
2. 指出分支名稱與 review focus

目前階段它仍是草稿文件，不會自動送出 GitLab MR。

## 以「新增 Test 按鈕」為例的閱讀重點

當你要規畫在 Windows Form UI 加一個 Test 按鈕時，建議使用者在 spec 內確認以下幾件事：

1. 主畫面是否真的是 Form1
2. 是否需要修改 Form1.Designer.cs 來加入按鈕元件
3. 是否需要在 Form1.cs 增加 Click event handler
4. 是否需要調整按鈕名稱、文字、位置與 TabIndex
5. 沒有自動化測試時，是否已列出手動驗證步驟，例如：
   - 程式可正常啟動
   - Test 按鈕會顯示在 UI 上
   - 點擊按鈕不會造成例外
   - 視窗排版沒有被破壞

## 建議的使用流程

目前階段建議每次修改需求都遵循以下流程：

1. 先在前端建立 task
2. 再手動執行 agent
3. 回前端確認 task 變成 ReviewPending
4. 先閱讀 impact-analysis 與 validation-checklist
5. 確認規畫內容足夠後，再決定是否進入後續實作

## 常見問題

### 前端看不到剛建立的 project

可能原因：

1. project binding 還沒建立
2. backend 不是你正在使用的那個 port

建議處理方式：

1. 重新執行建立 project binding 的 PowerShell
2. 確認前端與 backend 都指向 http://127.0.0.1:8000

### 建立 task 後一直停在 Queued

可能原因：

1. desktop agent 還沒執行
2. SPEC_PILOT_API_BASE_URL 設錯

建議處理方式：

1. 手動執行 scripts\run-agent.bat
2. 確認 agent 命令列輸出的 API base URL 是 http://127.0.0.1:8000

### 右側沒有看到 diagnostics

可能原因：

1. backend 還在跑舊版
2. frontend 還在跑舊版
3. agent 尚未把 diagnostics 寫回 backend

建議處理方式：

1. 重啟 backend
2. 重啟 frontend
3. 重新建立一筆 task，再跑一次 agent

### 掃描不到 Test_Project

可能原因：

1. SPEC_PILOT_REPO_PATH 沒有指到 Test_Project
2. VS Code CLI 路徑錯誤

建議處理方式：

1. 確認這個值：
   D:\38.AutoTuningTool_Spec-Driven_Development\Source_Code\Test_Project
2. 確認 code.cmd 路徑正確

## 目前階段的最佳實務

1. 一次只建立一個清楚、單一目標的 UI 修改需求。
2. Request title 要直接描述修改目標，例如 Add Test button to WinForms UI。
3. Change request 內要寫清楚目標 form、預期行為、是否需要事件處理。
4. 對 WinForms 舊式專案，優先檢查 Form.cs、Form.Designer.cs、Settings.settings。
5. 在沒有 test project 的情況下，務必把手動驗證條件寫進需求內容。

## 結語

依照目前版本的設計，使用者已經可以透過前端頁面規畫 Test_Project 這種 WinForms 舊式桌面專案的修改需求，並在前端看到：

1. 產生出的 spec artifact
2. legacy desktop project 資訊
3. config 類型與設定檔位置

對於「在 Windows Form UI 上加上一個 Test 按鈕」這個案例，這套流程已足以完成規畫、審查與交付前準備。