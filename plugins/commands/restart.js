module.exports.config = {
  name: "restart",
  aliases: ["rs"],
  version: "1.0.0",
  role: 2,
  author: "ShinTHL09",
  description: "Khoi dong lai bot",
  category: "He thong",
  usage: "restart",
  cooldowns: 2,
  dependencies: {}
};

module.exports.run = async ({ event, api }) => {
  const { threadId, type } = event;

  await api.sendMessage("Tien hanh khoi dong lai bot", threadId, type);
  return process.exit(2);
};
