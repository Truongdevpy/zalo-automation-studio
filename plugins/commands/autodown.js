const fs = require("fs");
const path = require("path");
const axios = require("axios");
const { Reactions } = require("zca-js");
const { processVideo, processAudio } = require("../../utils/index");

module.exports.config = {
    name: "autodown",
    version: "2.0.4",
    role: 2,
    author: "ShinTHL09, NLam182 (fix by ChatGPT)",
    description: "Tự động tải media từ nhiều nền tảng",
    category: "Tiện ích",
    usage: "Gửi link vào nhóm",
    cooldowns: 5
};

module.exports.handleEvent = async function ({ api, event }) {
    if (!event?.data) return;

    let url = null;

    // Bắt link từ tin nhắn
    if (
        event.data.msgType === "chat.recommended" &&
        event.data.content?.action === "recommened.link"
    ) {
        url = event.data.content.href;
    } else if (typeof event.data.content === "string") {
        const match = event.data.content.match(/https?:\/\/[^\s]+/);
        if (match) url = match[0];
    }

    if (!url) return;

    const patterns = [
        /tiktok\.com/, /youtube\.com/, /youtu\.be/, /facebook\.com/,
        /instagram\.com/, /twitter\.com/, /x\.com/, /capcut\.com/,
        /threads\.net/, /soundcloud\.com/, /spotify\.com/, /zingmp3\.vn/,
        /reddit\.com/, /vimeo\.com/, /bilibili\.com/, /telegram\.org/,
        /pinterest\.com/, /vk\.com/, /ok\.ru/
    ];

    if (!patterns.some(p => p.test(url))) return;

    const { threadId, type } = event;

    // Reaction đang xử lý
    try {
        await api.addReaction(Reactions.LIKE, {
            data: { msgId: event.data.msgId, cliMsgId: event.data.cliMsgId },
            threadId,
            type
        });
    } catch {}

    let apiData;
    try {
        const res = await axios.get(
            "https://api.zeidteam.xyz/media-downloader/atd2",
            { params: { url }, timeout: 20000 }
        );
        apiData = res.data;
    } catch (e) {
        return api.sendMessage(
            { msg: "❌ Lỗi gọi API tải media", ttl: 10000 },
            threadId,
            type
        );
    }

    if (!apiData?.medias?.length) {
        return api.sendMessage(
            { msg: "😮 Không tìm thấy media", ttl: 10000 },
            threadId,
            type
        );
    }

    const videos = apiData.medias.filter(i => i.type === "video");
    const images = apiData.medias.filter(i => i.type === "image");
    const audios = apiData.medias.filter(i => i.type === "audio");

    const video =
        videos.find(v => v.quality === "hd_no_watermark") ||
        videos.find(v => v.quality === "no_watermark") ||
        videos[0];

    const meta = [];
    if (apiData.author) meta.push(`👤 ${apiData.author}`);
    if (apiData.title) meta.push(`📌 ${apiData.title}`);

    const messageBody = `🎦 AUTODOWN\n${meta.join("\n")}`;

    /* ================= VIDEO ================= */
    if (video) {
        try {
            const videoPath = await downloadMedia(video.url, "video");
            const data = await processVideo(videoPath, threadId, type);

            await api.sendVideo({
                msg: messageBody,
                videoUrl: data.videoUrl,
                thumbnailUrl: data.thumbnailUrl,
                duration: data.metadata.duration,
                width: data.metadata.width,
                height: data.metadata.height,
                ttl: 300000
            }, threadId, type);

            cleanup(videoPath);
            reactDone(api, event, threadId, type);
            return;
        } catch (e) {
            console.error("Video error:", e);
        }
    }

    /* ================= IMAGE ================= */
    if (images.length) {
        try {
            const files = [];
            for (const img of images.slice(0, 5)) {
                files.push(await downloadMedia(img.url, "image"));
            }

            await api.sendMessage({
                msg: messageBody,
                attachments: files,
                ttl: 300000
            }, threadId, type);

            files.forEach(cleanup);

            if (audios[0]) {
                const aPath = await downloadMedia(audios[0].url, "audio");
                const voiceUrl = await processAudio(aPath, threadId, type);
                await api.sendVoice({ voiceUrl, ttl: 300000 }, threadId, type);
                cleanup(aPath);
            }

            reactDone(api, event, threadId, type);
            return;
        } catch (e) {
            console.error("Image error:", e);
        }
    }

    /* ================= AUDIO ================= */
    if (audios[0]) {
        try {
            const aPath = await downloadMedia(audios[0].url, "audio");
            const voiceUrl = await processAudio(aPath, threadId, type);

            await api.sendVoice({ voiceUrl, ttl: 300000 }, threadId, type);
            cleanup(aPath);

            reactDone(api, event, threadId, type);
            return;
        } catch (e) {
            console.error("Audio error:", e);
        }
    }

    return api.sendMessage(
        { msg: "😢 Không thể tải media", ttl: 10000 },
        threadId,
        type
    );
};

/* ================= COMMAND ================= */
module.exports.run = async ({ api, event }) => {
    api.sendMessage(
        { msg: "📥 Chỉ cần gửi link → bot tự tải media", ttl: 5000 },
        event.threadId,
        event.type
    );
};

/* ================= UTILS ================= */
async function downloadMedia(url, type) {
    const tempDir = path.join(__dirname, "temp");
    if (!fs.existsSync(tempDir)) fs.mkdirSync(tempDir, { recursive: true });

    const ext = type === "video" ? "mp4" : type === "audio" ? "mp3" : "jpg";
    const filePath = path.join(tempDir, `${type}_${Date.now()}.${ext}`);

    const res = await axios.get(url, {
        responseType: "stream",
        timeout: 30000,
        headers: { "User-Agent": "Mozilla/5.0" }
    });

    const writer = fs.createWriteStream(filePath);
    res.data.pipe(writer);

    return new Promise((resolve, reject) => {
        writer.on("finish", () => resolve(filePath));
        writer.on("error", reject);
    });
}

function cleanup(file) {
    if (file && fs.existsSync(file)) fs.unlinkSync(file);
}

function reactDone(api, event, threadId, type) {
    try {
        api.addReaction(Reactions.NONE, {
            data: { msgId: event.data.msgId, cliMsgId: event.data.cliMsgId },
            threadId, type
        });
        api.addReaction(Reactions.HEART, {
            data: { msgId: event.data.msgId, cliMsgId: event.data.cliMsgId },
            threadId, type
        });
    } catch {}
}
