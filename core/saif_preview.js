// The browser keeps playing the full video while the server works on a smaller JPEG.
export default function ({parentElement, data, setTriggerValue}) {
  const video = parentElement.querySelector("video")
  const label = parentElement.querySelector("span")
  const overlay = parentElement.querySelector("canvas")
  const stopped = () => !video.isConnected || (data.closes && Date.now() >= data.closes)

  function release() {
    clearTimeout(video.timer)
    clearTimeout(video.deadline)
    video.srcObject?.getTracks().forEach(track => track.stop())
    video.srcObject = null
  }

  function fail() {
    release()
    if (!stopped()) setTriggerValue("frame", "error")
  }

  // A new serial number means that the previous check is complete. Never queue old frames.
  function sample() {
    if (stopped()) return release()
    if (!video.videoWidth || video.readyState < 2) {
      video.timer = setTimeout(sample, 80)
      return
    }
    if (video.sent === data.serial) return
    video.sent = data.serial
    const frame = document.createElement("canvas")
    const scale = Math.min(1, 560 / Math.max(video.videoWidth, video.videoHeight))
    frame.width = Math.round(video.videoWidth * scale)
    frame.height = Math.round(video.videoHeight * scale)
    frame.getContext("2d").drawImage(video, 0, 0, frame.width, frame.height)
    setTriggerValue("frame", frame.toDataURL("image/jpeg", 0.9).split(",")[1])
  }

  if (!video.opened) {
    video.opened = true
    if (!navigator.mediaDevices?.getUserMedia) { fail(); return release }
    navigator.mediaDevices.getUserMedia({video: {width: 1280, height: 720}, audio: false})
      .then(stream => {
        video.srcObject = stream
        if (stopped()) return release()
        stream.getVideoTracks()[0].onended = fail
        video.play().catch(fail)
      }).catch(fail)
  }
  clearTimeout(video.deadline)
  if (data.closes) video.deadline = setTimeout(release, Math.max(0, data.closes - Date.now()))
  clearTimeout(video.timer)
  video.timer = setTimeout(sample, 90)

  if (data.faces) {
    label.textContent = data.faces.length ? "Live  •  Checking faces" : "Live  •  Waiting for a face"
    overlay.width = data.width
    overlay.height = data.height
    const ctx = overlay.getContext("2d")
    ctx.font = "bold 13px system-ui"
    for (const {box, name, status} of data.faces) {
      const [top, right, bottom, left] = box
      ctx.strokeStyle = status === "Unknown" ? "#ffce70" : "#6bffd1"
      ctx.lineWidth = 2
      ctx.strokeRect(left, top, right - left, bottom - top)
      const text = name.slice(0, 20)
      const w = ctx.measureText(text).width + 14
      const x = Math.max(0, Math.min(left, overlay.width - w))
      const y = Math.min(bottom, overlay.height - 23)
      ctx.fillStyle = ctx.strokeStyle
      ctx.fillRect(x, y, w, 23)
      ctx.fillStyle = "#101e3f"
      ctx.fillText(text, x + 7, y + 16)
    }
  }
  return release
}
