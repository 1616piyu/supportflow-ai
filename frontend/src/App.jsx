
import { useEffect, useRef, useState } from 'react'
import './App.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api/v1/chat'

function App() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Hello! Welcome to SupportFlow AI. How can I help you today?',
    },
  ])

  const [input, setInput] = useState('')
  const [conversationId, setConversationId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [isListening, setIsListening] = useState(false)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const [voiceEnabled, setVoiceEnabled] = useState(true)

  const recognitionRef = useRef(null)
  const messagesEndRef = useRef(null)

  // Detect browser speech capabilities without setting state in an effect.
  const SpeechRecognition =
    typeof window !== 'undefined'
      ? window.SpeechRecognition || window.webkitSpeechRecognition
      : null

  const speechSupported = Boolean(
    SpeechRecognition &&
    typeof window !== 'undefined' &&
    'speechSynthesis' in window
  )

  // Initialize browser speech recognition.
  useEffect(() => {
    if (!SpeechRecognition) {
      return undefined
    }

    const recognition = new SpeechRecognition()

    recognition.lang = 'en-IN'
    recognition.continuous = false
    recognition.interimResults = false

    recognition.onstart = () => {
      setIsListening(true)
      setError('')
    }

    recognition.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript

      if (transcript) {
        setInput(transcript)
      }
    }

    recognition.onerror = (event) => {
      const errorMessages = {
        'not-allowed':
          'Microphone permission was denied. Please allow microphone access in your browser.',
        'no-speech': 'No speech detected. Please try again.',
        'audio-capture':
          'No microphone was detected. Check your microphone connection.',
        network: 'Speech recognition network error. Please try again.',
      }

      setError(
        errorMessages[event.error] ||
        'Speech recognition failed. Please try again.'
      )
    }

    recognition.onend = () => {
      setIsListening(false)
    }

    recognitionRef.current = recognition

    return () => {
      recognition.onend = null
      recognition.onerror = null
      recognition.onresult = null

      try {
        recognition.stop()
      } catch {
        // Recognition may already be stopped.
      }

      recognitionRef.current = null
    }
  }, [SpeechRecognition])

  // Keep the latest chat message visible.
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: 'smooth',
      block: 'end',
    })
  }, [messages, loading])

  // Read an assistant response aloud.
  const speakResponse = (text) => {
    if (!voiceEnabled || !speechSupported || !text) {
      return
    }

    window.speechSynthesis.cancel()

    const utterance = new SpeechSynthesisUtterance(text)

    utterance.lang = 'en-IN'
    utterance.rate = 1
    utterance.pitch = 1

    utterance.onstart = () => {
      setIsSpeaking(true)
    }

    utterance.onend = () => {
      setIsSpeaking(false)
    }

    utterance.onerror = () => {
      setIsSpeaking(false)
    }

    window.speechSynthesis.speak(utterance)
  }

  // Start or stop microphone input.
  const toggleListening = () => {
    const recognition = recognitionRef.current

    if (!recognition) {
      setError('Speech recognition is not supported in this browser.')
      return
    }

    if (isListening) {
      recognition.stop()
      return
    }

    window.speechSynthesis?.cancel()
    setIsSpeaking(false)

    try {
      recognition.start()
    } catch {
      setError(
        'Unable to start the microphone. Please try again.'
      )
    }
  }

  // Send a message to the FastAPI backend.
  const sendMessage = async (event) => {
    event?.preventDefault()

    const messageText = input.trim()

    if (!messageText || loading) {
      return
    }

    if (isListening) {
      recognitionRef.current?.stop()
    }

    window.speechSynthesis?.cancel()
    setIsSpeaking(false)

    setError('')
    setInput('')
    setLoading(true)

    setMessages((previous) => [
      ...previous,
      {
        role: 'user',
        content: messageText,
      },
    ])

    try {
      const response = await fetch(API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: messageText,
          conversation_id: conversationId,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail ||
          data.message ||
          `Request failed with status ${response.status}.`
        )
      }

      if (data.conversation_id) {
        setConversationId(data.conversation_id)
      }

      setMessages((previous) => [
        ...previous,
        {
          role: 'assistant',
          content: data.response,
          intent: data.intent,
          confidence: data.confidence,
          needsHuman: data.needs_human,
          nextAction: data.next_action,
        },
      ])

      speakResponse(data.response)
    } catch (err) {
      setError(
        err.message ||
        'Unable to connect to SupportFlow AI. Please try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  // Stop speech playback.
  const stopSpeaking = () => {
    window.speechSynthesis?.cancel()
    setIsSpeaking(false)
  }

  // Start a fresh conversation.
  const startNewConversation = () => {
    recognitionRef.current?.stop()
    window.speechSynthesis?.cancel()

    setIsListening(false)
    setIsSpeaking(false)
    setConversationId(null)
    setInput('')
    setError('')

    setMessages([
      {
        role: 'assistant',
        content:
          'Hello! Welcome to SupportFlow AI. How can I help you today?',
      },
    ])
  }

  return (
    <div className="app-container">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">S</div>
          <div>
            <h1>SupportFlow AI</h1>
            <p>Customer Support Assistant</p>
          </div>
        </div>

        <button
          className="new-chat-button"
          onClick={startNewConversation}
          type="button"
        >
          + New conversation
        </button>
      </header>

      <main className="chat-layout">
        <section className="chat-card">
          <div className="chat-header">
            <div className="assistant-avatar">S</div>

            <div>
              <h2>Support Assistant</h2>
              <p>AI assistant · Online</p>
            </div>
          </div>

          <div className="messages-container">
            {messages.map((message, index) => (
              <div
                className={`message-row ${message.role === 'user' ? 'user-message' : ''
                  }`}
                key={`${index}-${message.role}`}
              >
                {message.role === 'assistant' && (
                  <div className="message-avatar">S</div>
                )}

                <div className="message-content">
                  <div className="message-bubble">
                    {message.content}
                  </div>

                  {message.role === 'assistant' && message.intent && (
                    <div className="message-meta">
                      Intent: {message.intent}
                      {message.needsHuman
                        ? ' · Human support requested'
                        : ''}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div className="message-row">
                <div className="message-avatar">S</div>
                <div className="message-bubble loading-message">
                  Thinking...
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {error && (
            <div className="error-message" role="alert">
              {error}
            </div>
          )}

          <form className="chat-input-area" onSubmit={sendMessage}>
            <input
              type="text"
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Type or speak your message..."
              disabled={loading}
              aria-label="Your message"
            />

            <button
              className={`mic-button ${isListening ? 'listening' : ''
                }`}
              type="button"
              onClick={toggleListening}
              disabled={!speechSupported || loading}
              title={
                isListening
                  ? 'Stop listening'
                  : 'Start voice input'
              }
              aria-label={
                isListening
                  ? 'Stop microphone'
                  : 'Start microphone'
              }
            >
              {isListening ? '⏹' : '🎤'}
            </button>

            <button
              className="send-button"
              type="submit"
              disabled={!input.trim() || loading}
            >
              Send
            </button>
          </form>

          <div className="voice-controls">
            <label>
              <input
                type="checkbox"
                checked={voiceEnabled}
                onChange={(event) =>
                  setVoiceEnabled(event.target.checked)
                }
              />
              Read assistant responses aloud
            </label>

            {isSpeaking && (
              <button type="button" onClick={stopSpeaking}>
                Stop speaking
              </button>
            )}
          </div>

          <div className="page-footer">
            {speechSupported
              ? 'Voice input and speech output available.'
              : 'Voice features are not supported in this browser.'}
          </div>
        </section>

        <aside className="info-panel">
          <div className="info-card">
            <h2>How can I help?</h2>
            <p>Ask me about:</p>

            <div className="suggestion">
              <span>📦</span>
              <div>
                <strong>Order tracking</strong>
                <p>Track your recent order</p>
              </div>
            </div>

            <div className="suggestion">
              <span>↩️</span>
              <div>
                <strong>Refunds &amp; returns</strong>
                <p>Understand refund policies</p>
              </div>
            </div>

            <div className="suggestion">
              <span>💡</span>
              <div>
                <strong>Product information</strong>
                <p>Get product-related answers</p>
              </div>
            </div>

            <div className="suggestion">
              <span>👤</span>
              <div>
                <strong>Human support</strong>
                <p>Request assistance from an agent</p>
              </div>
            </div>
          </div>

          <div className="conversation-status">
            <span>Conversation status</span>
            <strong>Active</strong>
          </div>
        </aside>
      </main>
    </div>
  )
}

export default App