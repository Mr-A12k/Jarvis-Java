import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { setTimeout as wait } from "node:timers/promises";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import puppeteer from "puppeteer-core";

const jar = process.env.JARVIS_TEST_JAR ? resolve(process.env.JARVIS_TEST_JAR)
  : fileURLToPath(new URL("../backend/target/jarvis-backend-0.1.0-SNAPSHOT.jar", import.meta.url));
const executablePath = [process.env.CHROME_BIN, "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "/usr/bin/chromium", "/usr/bin/google-chrome"].find(path => path && existsSync(path));
assert.ok(executablePath && existsSync(jar), "Build the JAR and set CHROME_BIN.");
const cwd = mkdtempSync(join(tmpdir(), "jarvis-browser-"));
// Keep a listener on the isolated model port. The Windows launcher otherwise
// starts a real Ollama process when a loopback endpoint is unoccupied.
const offlineModel = createServer((_request, response) => {
  response.writeHead(503, { "Content-Type": "application/json" });
  response.end('{"error":"Offline test"}');
});
await new Promise((resolve, reject) => {
  offlineModel.once("error", reject);
  offlineModel.listen(0, "127.0.0.1", resolve);
});
const java = process.env.JAVA_HOME ? join(process.env.JAVA_HOME, "bin", "java") : "java";
const server = spawn(java, ["-Xmx320m", "-XX:+UseSerialGC", "-XX:ActiveProcessorCount=2", "-jar", jar, "--server.port=0", "--jarvis.auth-mode=local", "--jarvis.db-url=",
  "--jarvis.ollama-url=http://127.0.0.1:" + offlineModel.address().port], {cwd, windowsHide:true, stdio:["ignore","pipe","inherit"]});
let port, browser;
server.stdout.on("data", data => {
  const output = data.toString();
  port ||= /Netty started on port (\d+)/.exec(output)?.[1];
  const decoder = output.match(/Local decoder returned no usable result, exit=-?\d+ shortContext=(true|false)/);
  if (decoder) console.warn(decoder[0]);
});
try {
  for (let i = 0; !port && server.exitCode === null && i < 120; i++) await wait(500);
  assert.ok(port, "Backend failed to start");
  const fixture = process.env.JARVIS_TEST_WAV;
  const args = fixture ? ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
    "--use-file-for-fake-audio-capture=" + resolve(fixture) + "%noloop"] : [];
  browser = await puppeteer.launch({executablePath, headless:true, args});
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  for (const width of [1366,390]) {
    await page.setViewport({ width, height:844 });
    await page.goto("http://127.0.0.1:" + port);
    const input = await page.waitForSelector(".composer textarea",{visible:true});
    assert.equal(await input.evaluate(el => el.getAttribute("aria-label")), "Message JARVIS");
    assert.ok(await page.evaluate(() => document.body.scrollWidth <= innerWidth), "Horizontal overflow");
    await input.type("desktop status");
    await input.press("Enter");
    await page.waitForFunction(() => document.body.innerText.includes("Platform:"));
    await page.waitForSelector(".task-steps");
    console.log("Task result rendered at width",width);
  }
  const selector = 'select[aria-label="Dictation language"]';
  await page.select(selector, "ta");
  await page.reload();
  await page.waitForSelector(selector);
  assert.equal(await page.$eval(selector, el => el.value), "ta");
  for (const [question, expected] of [
    ["What is seven plus five?", "12"],
    ["ஒன்று கூட்டல் ஒன்று எத்தனை?", "2"],
    ["ஏழு minus இரண்டு", "5"],
  ]) {
    await page.focus(".composer textarea");
    await page.keyboard.sendCharacter(question);
    await page.keyboard.press("Enter");
    try {
      await page.waitForFunction(value => document.body.innerText.includes("Calculator result: " + value),
        { timeout: 15000 }, expected);
    } catch (error) {
      console.error(question, await page.evaluate(() => document.body.innerText.slice(-500)));
      throw error;
    }
    await page.waitForSelector(".composer textarea:enabled");
  }
  console.log("English, Tamil and mixed-language calculations passed");
  if (fixture) {
    const lang = process.env.JARVIS_TEST_LANGUAGE || "en";
    await page.select(selector, lang);
    const transcript = page.waitForResponse(response =>
      response.url().endsWith("/speech/transcribe?language=" + lang), {timeout: 180000});
    await page.click('button[title="Dictate locally in English or Tamil"]');
    await page.waitForSelector('button[title="Stop recording"]');
    await wait(4100);
    await page.click('button[title="Stop recording"]');
    const response = await transcript;
    assert.equal(response.status(), 200, await response.text());
    const { text } = await response.json();
    assert.ok(text.trim(), "No speech decoded");
    await page.waitForFunction(expected => document.querySelector(".composer textarea").value === expected, {}, text.trim());
    console.log("Editable synthetic transcript", lang, JSON.stringify(text));
    await page.focus(".composer textarea");
    await page.keyboard.down("Control");
    await page.keyboard.press("a");
    await page.keyboard.up("Control");
    await page.keyboard.press("Backspace");
    // Submit only our controlled correction, never the decoder's untrusted words.
    const corrected = lang === "ta" ? "மூன்று கூட்டல் ஆறு எத்தனை?" : "What is three plus six?";
    await page.keyboard.sendCharacter(corrected);
    await page.waitForFunction(() => document.querySelector(".transcript-review")?.innerText.includes("Remember correction"));
    await page.click(".transcript-review button");
    await page.waitForFunction(() => document.querySelector(".transcript-review")?.innerText.includes("Saved in this browser"));
    await page.focus(".composer textarea");
    await page.keyboard.press("Enter");
    await page.waitForFunction(() => document.body.innerText.includes("Calculator result: 9"));
    await page.waitForSelector(".composer textarea:enabled");
    console.log("Corrected transcript executed locally");
  }
  await page.focus(".composer textarea");
  await page.keyboard.sendCharacter("Draft an email about a meeting");
  assert.equal(await page.$eval(".composer textarea", el => el.value), "Draft an email about a meeting");
  await page.keyboard.press("Enter");
  try {
    await page.waitForSelector(".mail-review", { timeout: 15000 });
  } catch (error) {
    console.error(await page.evaluate(() => document.body.innerText.slice(-600)));
    throw error;
  }
  const sendDisabled = () => page.$eval(".mail-review button:last-of-type", button => button.disabled);
  await page.type('.mail-review input[type="email"]', "test@example.invalid");
  await page.type(".mail-review input:not([type])", "Meeting");
  await page.type(".mail-review textarea", "Tomorrow");
  assert.ok(await sendDisabled());
  await page.click('.mail-review input[type="checkbox"]');
  assert.equal(await sendDisabled(), false);
  await page.type(".mail-review textarea", "?");
  assert.ok(await sendDisabled());
  assert.deepEqual(errors, []);
  console.log("Editing an email revokes approval");
} finally {
  offlineModel.close();
  offlineModel.closeAllConnections();
  await browser?.close();
  if (server.exitCode === null) {
    const exited = new Promise(resolve => server.once("exit", resolve));
    server.kill();
    await exited;
  }
  rmSync(cwd, { recursive: true, force: true, maxRetries: 8, retryDelay: 250 });
}
