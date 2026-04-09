const handleCommand = require("./handle/handleCommand");
const handleEvent = require("./handle/handleEvent");
const logger = require("../utils/logger");
const { updateMessageCache } = require("../utils/index");
const Threads = require("./controller/controllerThreads");

function startListening(api) {
  if (!api?.listener?.on || !api.listener.start) {
    logger.log("API listener khong hop le.", "error");
    return;
  }

  api.listener.on("message", async (event) => {
    try {
      updateMessageCache(event);

      const threadData = await Threads.getData(event.threadId);
      const threadInfo = threadData?.data || {};
      const prefix = threadInfo.prefix ? threadInfo.prefix : global.config.prefix;

      handleEvent("message", event, api);

      const content = event?.data?.content?.title ?? event?.data?.content;
      if (typeof content === "string" && content.startsWith(prefix)) {
        await handleCommand(content, event, api, threadInfo, prefix);
      }
    } catch (error) {
      logger.log(
        `[LISTENER:message] thread=${event?.threadId || "unknown"} ${error?.stack || error?.message || error}`,
        "error"
      );
    }
  });

  api.listener.on("group_event", (event) => {
    try {
      handleEvent("group_event", event, api);
    } catch (error) {
      logger.log(
        `[LISTENER:group_event] thread=${event?.threadId || "unknown"} ${error?.stack || error?.message || error}`,
        "error"
      );
    }
  });

  api.listener.on("reaction", (event) => {
    try {
      handleEvent("reaction", event, api);
    } catch (error) {
      logger.log(
        `[LISTENER:reaction] thread=${event?.threadId || "unknown"} ${error?.stack || error?.message || error}`,
        "error"
      );
    }
  });

  api.listener.on("undo", (event) => {
    try {
      handleEvent("undo", event, api);
    } catch (error) {
      logger.log(
        `[LISTENER:undo] thread=${event?.threadId || "unknown"} ${error?.stack || error?.message || error}`,
        "error"
      );
    }
  });

  api.listener.start();
  logger.log("Da bat dau lang nghe su kien", "info");
}

module.exports = startListening;
