// services/speechservice.js
export const speechService = {
  getSpeechRecognition: () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      console.warn('Web Speech API Recognition not supported in this browser.');
      return null;
    }
    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'en-US';
    return recognition;
  },

  speak: (text, onEnd) => {
    if (!('speechSynthesis' in window)) {
      console.warn('Web Speech API Synthesis not supported in this browser.');
      if (onEnd) onEnd();
      return;
    }
    
    // Stop current synthesis before starting
    window.speechSynthesis.cancel();
    
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    
    // Select friendly voice if available
    const voices = window.speechSynthesis.getVoices();
    const englishVoice = voices.find(v => v.lang.startsWith('en') && v.name.includes('Google')) 
      || voices.find(v => v.lang.startsWith('en')) 
      || voices[0];
    
    if (englishVoice) {
      utterance.voice = englishVoice;
    }

    if (onEnd) {
      utterance.onend = onEnd;
      utterance.onerror = (err) => {
        console.error('Speech synthesis utterance error', err);
        onEnd();
      };
    }
    
    window.speechSynthesis.speak(utterance);
  },

  cancel: () => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  }
};
export default speechService;
