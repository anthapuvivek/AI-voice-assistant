// pages/sandbox.jsx
import React, { useEffect, useRef, useState } from 'react';
import { speechService } from '../services/speechservice';
import { 
  Mic, 
  MicOff, 
  Send, 
  PhoneCall, 
  PhoneOff, 
  Volume2, 
  Sparkles, 
  User, 
  Info,
  Server,
  AlertTriangle
} from 'lucide-react';
import toast from 'react-hot-toast';

export const Sandbox = () => {
  const [useRag, setUseRag] = useState(true);
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [callStatus, setCallStatus] = useState('idle'); // idle, connecting, active, ended
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  
  const socketRef = useRef(null);
  const recognitionRef = useRef(null);
  const chatEndRef = useRef(null);
  const audioContextRef = useRef(null);

  // Auto-scroll chat to bottom
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isSpeaking]);

  // Clean up on unmount
  useEffect(() => {
    return () => {
      endCall();
      speechService.cancel();
    };
  }, []);

  const initSpeechRecognition = () => {
    const rec = speechService.getSpeechRecognition();
    if (!rec) {
      toast.error('Browser Speech Recognition not supported. Try using Google Chrome.');
      return;
    }

    rec.onstart = () => {
      setIsListening(true);
    };

    rec.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      if (transcript && socketRef.current) {
        // Send transcribed speech turn to websocket
        socketRef.current.send(JSON.stringify({
          event: 'user_text',
          text: transcript
        }));
        
        // Add turn to user view
        setMessages(prev => [...prev, { speaker: 'user', text: transcript, timestamp: new Date() }]);
      }
    };

    rec.onerror = (err) => {
      console.error('Speech recognition error', err);
      setIsListening(false);
    };

    rec.onend = () => {
      setIsListening(false);
    };

    recognitionRef.current = rec;
  };

  const startCall = () => {
    setCallStatus('connecting');
    setMessages([]);
    speechService.cancel();
    
    // Connect to backend sandbox WebSocket
    const wsUrl = 'ws://localhost:8000/voice/sandbox';
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      setCallStatus('active');
      socketRef.current = ws;
      
      // Initialize sandbox configuration session
      ws.send(JSON.stringify({
        event: 'init',
        call_id: `sandbox_${Math.random().toString(36).substring(7)}`,
        caller_number: '+15551234'
      }));

      // Speak welcome message
      const welcomeText = "Welcome to the College Admissions Sandbox. I am your voice receptionist. How can I help you today?";
      setMessages([{ speaker: 'assistant', text: welcomeText, timestamp: new Date() }]);
      
      // Synthesize welcome locally in browser
      setIsSpeaking(true);
      speechService.speak(welcomeText, () => {
        setIsSpeaking(false);
        // Start listening after receptionist finishes welcoming
        toggleListening(true);
      });
    };

    ws.onmessage = async (event) => {
      // Handle binary response audio (if backend TTS is active)
      if (event.data instanceof Blob) {
        logger.info("Received synthesized speech binary chunk from server");
        // Play synthesized audio from backend
        try {
          const arrayBuffer = await event.data.arrayBuffer();
          if (!audioContextRef.current) {
            audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
          }
          const audioContext = audioContextRef.current;
          const audioBuffer = await audioContext.decodeAudioData(arrayBuffer);
          const source = audioContext.createBufferSource();
          source.buffer = audioBuffer;
          source.connect(audioContext.destination);
          
          setIsSpeaking(true);
          source.onended = () => {
            setIsSpeaking(false);
            toggleListening(true);
          };
          source.start(0);
        } catch (err) {
          console.error('Audio playback failed', err);
          setIsSpeaking(false);
        }
        return;
      }

      // Handle JSON text messages
      try {
        const payload = JSON.parse(event.data);
        
        if (payload.event === 'agent_response') {
          const reply = payload.text;
          const action = payload.action;
          const target = payload.target;
          
          setMessages(prev => [...prev, { speaker: 'assistant', text: reply, timestamp: new Date() }]);
          
          if (action === 'disconnect') {
            setIsSpeaking(true);
            speechService.speak(reply, () => {
              setIsSpeaking(false);
              endCall();
            });
          } else if (action === 'transfer') {
            const transferMsg = `${reply} (Routing call forwarding command to ${target})`;
            setIsSpeaking(true);
            speechService.speak(reply, () => {
              setIsSpeaking(false);
              setMessages(prev => [...prev, { speaker: 'system', text: `Call routed / Dial Forwarded to extension ${target}`, timestamp: new Date() }]);
              setCallStatus('ended');
            });
          } else {
            // Normal conversation turn - speak response locally if no audio blob follows
            setIsSpeaking(true);
            speechService.speak(reply, () => {
              setIsSpeaking(false);
              // Restart user speech recognition
              toggleListening(true);
            });
          }
        }
      } catch (err) {
        console.error('Failed to parse text message from sandbox socket', err);
      }
    };

    ws.onclose = () => {
      setCallStatus('ended');
      socketRef.current = null;
    };

    ws.onerror = (err) => {
      console.error('Sandbox socket error', err);
      toast.error('Failed to connect to voice sandbox server.');
      setCallStatus('idle');
    };

    // Prepare speech recognition
    initSpeechRecognition();
  };

  const endCall = () => {
    if (socketRef.current) {
      socketRef.current.close();
    }
    if (recognitionRef.current) {
      recognitionRef.current.abort();
    }
    speechService.cancel();
    setCallStatus('idle');
    setIsListening(false);
    setIsSpeaking(false);
  };

  const toggleListening = (forceValue) => {
    const targetState = forceValue !== undefined ? forceValue : !isListening;
    if (!recognitionRef.current) return;
    
    if (targetState) {
      speechService.cancel();
      setIsSpeaking(false);
      try {
        recognitionRef.current.start();
      } catch (e) {
        // Recognition already started
      }
    } else {
      recognitionRef.current.stop();
    }
  };

  const handleSendText = (e) => {
    e.preventDefault();
    if (!inputText || !socketRef.current) return;

    // Send direct text chat payload
    socketRef.current.send(JSON.stringify({
      event: 'user_text',
      text: inputText
    }));

    setMessages(prev => [...prev, { speaker: 'user', text: inputText, timestamp: new Date() }]);
    setInputText('');
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-stretch min-h-[calc(100vh-12rem)] animate-fadeIn">
      {/* Sandbox Left Controls */}
      <div className="glass rounded-xl p-6 flex flex-col justify-between space-y-6">
        <div className="space-y-6">
          <div className="flex items-center gap-3 border-b border-slate-800/80 pb-4">
            <div className="p-2.5 bg-violet-500/10 border border-violet-500/20 rounded-xl text-violet-400">
              <Server size={20} />
            </div>
            <div>
              <h3 className="font-bold text-slate-100">Receptionist Sandbox</h3>
              <p className="text-xs text-slate-400">Real-time simulation environment</p>
            </div>
          </div>

          {/* Guidelines */}
          <div className="p-4 bg-slate-900/40 border border-slate-800/80 rounded-xl space-y-3">
            <h5 className="text-xs font-semibold text-slate-300 uppercase flex items-center gap-1.5">
              <Info size={14} className="text-violet-400" /> Operational Rules
            </h5>
            <ul className="text-[11px] text-slate-400 space-y-1.5 list-disc pl-4 leading-relaxed">
              <li>Must only answer utilizing official college documents.</li>
              <li>Politics, medicine, and out-of-scope prompts are blocked.</li>
              <li>Abusive callers trigger warnings and automatic hang-ups.</li>
              <li>Emergencies immediately redirect to Campus Security.</li>
            </ul>
          </div>

          {/* Mode parameters */}
          <div className="space-y-4">
            <div className="flex items-center justify-between p-3.5 bg-slate-900/40 border border-slate-800/80 rounded-xl">
              <div>
                <p className="text-xs font-semibold text-slate-200">Force RAG Retrieval</p>
                <p className="text-[10px] text-slate-400">Restricts knowledge search to uploaded PDFs</p>
              </div>
              <input
                type="checkbox"
                checked={useRag}
                onChange={(e) => setUseRag(e.target.checked)}
                className="w-4 h-4 rounded text-violet-600 focus:ring-violet-500 bg-slate-800 border-slate-700"
              />
            </div>
          </div>
        </div>

        {/* Action Button trigger */}
        <div className="pt-6 border-t border-slate-800/80">
          {callStatus === 'idle' || callStatus === 'ended' ? (
            <button
              onClick={startCall}
              className="w-full py-4 bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 text-white rounded-xl font-semibold text-sm tracking-wide transition duration-300 shadow-lg shadow-violet-950/40 flex items-center justify-center gap-2"
            >
              <PhoneCall size={18} /> Call Receptionist
            </button>
          ) : (
            <button
              onClick={endCall}
              className="w-full py-4 bg-rose-600 hover:bg-rose-500 text-white rounded-xl font-semibold text-sm tracking-wide transition duration-300 shadow-lg shadow-rose-950/40 flex items-center justify-center gap-2"
            >
              <PhoneOff size={18} /> Hang Up Call
            </button>
          )}
        </div>
      </div>

      {/* Sandbox Live Chat dialogue box */}
      <div className="lg:col-span-2 glass rounded-xl flex flex-col justify-between overflow-hidden">
        {/* Dialogue Header */}
        <div className="p-4 bg-slate-950/40 border-b border-slate-800/80 flex items-center justify-between px-6">
          <div className="flex items-center gap-2.5">
            <div className={`w-2.5 h-2.5 rounded-full ${callStatus === 'active' ? 'bg-emerald-500 animate-ping' : 'bg-slate-700'}`}></div>
            <span className="text-xs uppercase tracking-widest font-bold text-slate-300">
              {callStatus === 'active' ? 'Call Session Active' : callStatus === 'connecting' ? 'Establishing Line...' : 'Line Inactive'}
            </span>
          </div>

          {callStatus === 'active' && (
            <div className="flex items-center gap-2 text-xs text-slate-400">
              {isSpeaking && (
                <span className="flex items-center gap-1 text-violet-400 font-semibold animate-pulse">
                  <Volume2 size={14} /> Receptionist Speaking
                </span>
              )}
              {isListening && (
                <span className="flex items-center gap-1 text-emerald-400 font-semibold animate-pulse">
                  <Mic size={14} /> Mic Listening
                </span>
              )}
            </div>
          )}
        </div>

        {/* Scrollable Turn History */}
        <div className="flex-1 p-6 overflow-y-auto space-y-4 min-h-[300px] max-h-[450px]">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-slate-500 space-y-3">
              <PhoneCall size={40} className="stroke-1 text-slate-700" />
              <p className="text-sm">Initiate a call using the action button to begin conversation.</p>
            </div>
          ) : (
            <>
              {messages.map((m, idx) => {
                if (m.speaker === 'system') {
                  return (
                    <div key={idx} className="flex justify-center">
                      <span className="px-3 py-1.5 rounded bg-slate-900 border border-slate-800 text-[10px] uppercase font-bold tracking-widest text-violet-400 flex items-center gap-1.5">
                        <AlertTriangle size={12} /> {m.text}
                      </span>
                    </div>
                  );
                }

                const isUser = m.speaker === 'user';
                return (
                  <div key={idx} className={`flex gap-3 max-w-[80%] ${isUser ? 'ml-auto flex-row-reverse' : 'mr-auto'}`}>
                    <div className={`p-2.5 rounded-lg text-slate-400 flex-shrink-0 self-end ${isUser ? 'bg-violet-500/10 border border-violet-500/20' : 'bg-slate-800 border border-slate-700/50'}`}>
                      {isUser ? <User size={16} /> : <Sparkles size={16} />}
                    </div>
                    <div className={`p-4 rounded-2xl text-sm leading-relaxed ${isUser ? 'bg-violet-600 text-white rounded-br-none' : 'bg-slate-900 text-slate-100 border border-slate-850 rounded-bl-none'}`}>
                      <p className="font-semibold text-[10px] opacity-70 mb-1">
                        {isUser ? 'Caller' : 'Voice Receptionist'}
                      </p>
                      <p className="font-medium">"{m.text}"</p>
                    </div>
                  </div>
                );
              })}
              
              {isSpeaking && (
                <div className="flex gap-3 mr-auto max-w-[80%]">
                  <div className="p-2.5 rounded-lg bg-slate-800 border border-slate-700/50 text-slate-400 flex-shrink-0 self-end">
                    <Sparkles size={16} />
                  </div>
                  <div className="p-4 rounded-2xl bg-slate-900 border border-slate-850 rounded-bl-none text-slate-500 flex items-center gap-1">
                    <span className="w-1.5 h-1.5 bg-slate-600 rounded-full animate-bounce"></span>
                    <span className="w-1.5 h-1.5 bg-slate-600 rounded-full animate-bounce delay-100"></span>
                    <span className="w-1.5 h-1.5 bg-slate-600 rounded-full animate-bounce delay-200"></span>
                  </div>
                </div>
              )}
            </>
          )}
          <div ref={chatEndRef} />
        </div>

        {/* Footer form inputs */}
        <div className="p-4 bg-slate-950/40 border-t border-slate-800/80 px-6">
          <form onSubmit={handleSendText} className="flex gap-4">
            <input
              type="text"
              placeholder={callStatus === 'active' ? "Type a message or press the microphone..." : "Establishing call connection needed..."}
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              disabled={callStatus !== 'active'}
              className="flex-1 px-4 py-2.5 rounded-lg glass-input text-sm"
            />
            
            {callStatus === 'active' && (
              <button
                type="button"
                onClick={() => toggleListening()}
                className={`p-3 rounded-lg border transition ${isListening ? 'bg-emerald-600 hover:bg-emerald-500 border-emerald-500 text-white' : 'bg-slate-800 hover:bg-slate-700 border-slate-700 text-slate-400'}`}
                title={isListening ? "Stop listening" : "Record voice input"}
              >
                {isListening ? <MicOff size={18} /> : <Mic size={18} />}
              </button>
            )}

            <button
              type="submit"
              disabled={callStatus !== 'active' || !inputText}
              className="p-3 bg-violet-600 hover:bg-violet-500 disabled:opacity-30 text-white rounded-lg transition"
            >
              <Send size={18} />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
export default Sandbox;
