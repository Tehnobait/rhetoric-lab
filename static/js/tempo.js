// Тренажёр темпа речи и запись с микрофона (MediaRecorder API)
(function () {
  "use strict";
  var NORM_MIN = 110;
  var NORM_MAX = 140;
  var MIN_SECONDS = 3;

  function formatTime(totalSec) {
    var m = Math.floor(totalSec / 60);
    var s = Math.floor(totalSec % 60);
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  function fileExtension(mimeType) {
    if (mimeType.indexOf("audio/mp4") === 0) {
      return ".m4a";
    }
    if (mimeType.indexOf("ogg") !== -1) {
      return ".ogg";
    }
    return ".webm";
  }

  function verdict(wpm) {
    if (wpm < NORM_MIN) {
      return {text: "медленнее нормы", css: "tempo-slow"};
    }
    if (wpm > NORM_MAX) {
      return {text: "быстрее нормы", css: "tempo-fast"};
    }
    return {text: "в пределах нормы", css: "tempo-ok"};
  }

  function initTrainer(box) {
    var words = parseInt(box.dataset.words, 10) || 0;
    var startBtn = box.querySelector('[data-action="start"]');
    var stopBtn = box.querySelector('[data-action="stop"]');
    var transferBtn = box.querySelector('[data-action="transfer"]');
    var canTransfer = transferBtn !== null;
    var timer = box.querySelector('[data-role="timer"]');
    var micStatus = box.querySelector('[data-role="mic-status"]');
    var resultBox = box.querySelector('[data-role="result"]');
    var audioWrap = box.querySelector('[data-role="audio-wrap"]');
    var player = box.querySelector('[data-role="player"]');

    var startedAt = null;
    var timerId = null;
    var lastResult = null;
    var mediaRecorder = null;
    var audioChunks = [];
    var recordedFile = null;

    if (!startBtn || words === 0) {
      if (startBtn) { startBtn.disabled = true; }
      return;
    }

    function beginTimer() {
      startedAt = performance.now();
      lastResult = null;
      recordedFile = null;
      startBtn.disabled = true;
      stopBtn.disabled = false;
      resultBox.classList.add("d-none");
      audioWrap.classList.add("d-none");
      if (canTransfer) {
        transferBtn.classList.add("d-none");
      }
      timerId = setInterval(function () {
        timer.textContent = formatTime((performance.now() - startedAt) / 1000);
      }, 250);
    }

    startBtn.addEventListener("click", function () {
      if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder) {
        navigator.mediaDevices.getUserMedia({audio: true}).then(function (stream) {
          audioChunks = [];
          mediaRecorder = new MediaRecorder(stream);
          mediaRecorder.ondataavailable = function (e) {
            if (e.data && e.data.size > 0) { audioChunks.push(e.data); }
          };
          mediaRecorder.onstop = function () {
            stream.getTracks().forEach(function (t) { t.stop(); });
            if (audioChunks.length > 0) {
              var rawMime = mediaRecorder.mimeType || "audio/webm";
              var cleanMime = rawMime.split(";")[0];
              var ext = fileExtension(cleanMime);
              var blob = new Blob(audioChunks, {type: cleanMime});
              recordedFile = new File([blob], "speech_record" + ext, {type: cleanMime});
              player.src = URL.createObjectURL(blob);
              audioWrap.classList.remove("d-none");
            }
          };
          mediaRecorder.start();
          micStatus.textContent = "Идёт запись с микрофона…";
          beginTimer();
        }).catch(function () {
          micStatus.textContent = "Микрофон недоступен – запущен только замер темпа.";
          beginTimer();
        });
      } else {
        micStatus.textContent = "Замер темпа без записи с микрофона.";
        beginTimer();
      }
    });

    stopBtn.addEventListener("click", function () {
      clearInterval(timerId);
      if (mediaRecorder && mediaRecorder.state !== "inactive") {
        mediaRecorder.stop();
      }
      micStatus.textContent = "";
      var seconds = (performance.now() - startedAt) / 1000;
      startBtn.disabled = false;
      stopBtn.disabled = true;
      startBtn.textContent = "Заново";
      resultBox.classList.remove("d-none");
      if (seconds < MIN_SECONDS) {
        resultBox.className = "tempo-result mt-3 tempo-fast";
        resultBox.textContent = "Замер слишком короткий, прочитайте текст целиком.";
        return;
      }
      var wpm = Math.round(words * 60 / seconds);
      if (wpm > 350) {
        resultBox.className = "tempo-result mt-3 tempo-fast";
        resultBox.textContent = "Получился нереалистичный темп (" + wpm +
          " слов/мин) – вероятно, текст прочитан не полностью. Попробуйте снова.";
        return;
      }
      var v = verdict(wpm);
      lastResult = {wpm: wpm, sec: Math.round(seconds)};
      resultBox.className = "tempo-result mt-3 " + v.css;
      resultBox.textContent = "Темп: " + wpm + " слов/мин (" + v.text +
        "). Время чтения: " + formatTime(seconds) + ".";
      if (canTransfer) {
        transferBtn.classList.remove("d-none");
      }
    });

    if (canTransfer) {
      transferBtn.addEventListener("click", function () {
        if (!lastResult) {
          return;
        }
        var wpmInput = document.getElementById("id_tempo_wpm");
        var secInput = document.getElementById("id_duration_sec");
        var fileInput = document.getElementById("id_file");
        if (wpmInput && secInput) {
          wpmInput.value = lastResult.wpm;
          secInput.value = lastResult.sec;
          if (recordedFile && fileInput && window.DataTransfer) {
            var dt = new DataTransfer();
            dt.items.add(recordedFile);
            fileInput.files = dt.files;
          }
          wpmInput.closest("form").scrollIntoView({behavior: "smooth"});
          return;
        }
        if (box.dataset.transferUrl) {
          window.location.href = box.dataset.transferUrl +
            "?wpm=" + lastResult.wpm + "&sec=" + lastResult.sec;
        }
      });
    }
  }

  document.querySelectorAll(".tempo-trainer").forEach(initTrainer);
})();
