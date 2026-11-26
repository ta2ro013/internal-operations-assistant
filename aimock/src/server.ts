import { LLMock } from "@copilotkit/aimock";
import { registerScenario } from "./scenario";

const mock = new LLMock({
  host: "0.0.0.0",
  port: Number(process.env.PORT ?? 4010),
});
registerScenario(mock);
const url = await mock.start();
console.log(`aimock listening on ${url}`);
