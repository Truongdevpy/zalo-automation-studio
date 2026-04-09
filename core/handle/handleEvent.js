const logger = require("../../utils/logger");
const Users = require("../controller/controllerUsers");
const Threads = require("../controller/controllerThreads");

function buildReplyData(eventData = {}) {
  const data = eventData?.data || {};
  return {
    content: data.content,
    msgType: data.msgType,
    propertyExt: data.propertyExt,
    uidFrom: data.uidFrom,
    msgId: data.msgId,
    cliMsgId: data.cliMsgId,
    ts: data.ts,
    ttl: data.ttl
  };
}

function handleEvent(eventType, eventData, api) {
  const threadId = eventData?.threadId || "unknown";
  const replyData = buildReplyData(eventData);

  for (const [name, eventModule] of global.client.events) {
    const targetEvents = eventModule.config?.event_type;
    if (!Array.isArray(targetEvents) || !targetEvents.includes(eventType)) {
      continue;
    }

    try {
      if (typeof eventModule.run === "function") {
        Promise.resolve(
          eventModule.run({ api, event: eventData, eventType, Users, Threads, replyData })
        ).catch(error => {
          logger.log(
            `[EVENT:${name}] type=${eventType} thread=${threadId} ${error?.stack || error?.message || error}`,
            "error"
          );
        });
      }
    } catch (error) {
      logger.log(
        `[EVENT:${name}] type=${eventType} thread=${threadId} ${error?.stack || error?.message || error}`,
        "error"
      );
    }
  }

  for (const [name, commandModule] of global.client.commands) {
    if (typeof commandModule.handleEvent !== "function") {
      continue;
    }

    try {
      Promise.resolve(
        commandModule.handleEvent({ api, event: eventData, eventType, Users, Threads, replyData })
      ).catch(error => {
        logger.log(
          `[COMMAND_EVENT:${name}] type=${eventType} thread=${threadId} ${error?.stack || error?.message || error}`,
          "error"
        );
      });
    } catch (error) {
      logger.log(
        `[COMMAND_EVENT:${name}] type=${eventType} thread=${threadId} ${error?.stack || error?.message || error}`,
        "error"
      );
    }
  }
}

module.exports = handleEvent;
