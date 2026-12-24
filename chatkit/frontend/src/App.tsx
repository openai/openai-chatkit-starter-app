import { ChatKitPanel } from "./components/ChatKitPanel";

export default function App() {
  return (
    <>
      <ChatKitPanel />
      <footer>
        <a
          href="https://developers.openai.com/api/docs/guides/chatkit"
          target="_blank"
          rel="noreferrer"
        >
          ChatKit docs ↗
        </a>
        <a
          href="https://github.com/openai/openai-chatkit-starter-app"
          target="_blank"
          rel="noreferrer"
        >
          View source ↗
        </a>
      </footer>
    </>
  );
}
