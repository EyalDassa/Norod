import { useState, useEffect } from "react"
import { Save, Send, CheckCircle, XCircle, ExternalLink, Wifi } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { api } from "@/lib/api"

function StatusDot({ ok }) {
  if (ok === null) return null
  return ok
    ? <CheckCircle className="h-4 w-4 text-green-500" />
    : <XCircle className="h-4 w-4 text-red-500" />
}

export default function Settings() {
  const [form, setForm] = useState({
    brightdata_api_token: "",
    brightdata_web_unlocker_zone: "",
    telegram_bot_token: "",
    telegram_chat_id: "",
  })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [testing, setTesting] = useState(false)
  const [telegramOk, setTelegramOk] = useState(null)
  const [testingBD, setTestingBD] = useState(false)
  const [brightdataOk, setBrightdataOk] = useState(null)
  const [brightdataInfo, setBrightdataInfo] = useState("")
  const [error, setError] = useState("")

  useEffect(() => {
    api.settings.get().then((data) => {
      setForm(data)
      setLoading(false)
    }).catch(() => setLoading(false))
  }, [])

  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }))

  async function handleSave(e) {
    e.preventDefault()
    setSaving(true)
    setError("")
    setSaved(false)
    try {
      // Only send non-masked values (don't send bullet placeholders)
      const payload = {}
      for (const [k, v] of Object.entries(form)) {
        if (v && !v.startsWith("•")) payload[k] = v
      }
      await api.settings.update(payload)
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  async function handleTestBrightData() {
    setTestingBD(true)
    setBrightdataOk(null)
    setBrightdataInfo("")
    try {
      const data = await api.settings.testBrightData()
      setBrightdataOk(true)
      setBrightdataInfo(data.response || "")
    } catch (err) {
      setBrightdataOk(false)
      setBrightdataInfo(err.message || "")
    } finally {
      setTestingBD(false)
    }
  }

  async function handleTestTelegram() {
    setTesting(true)
    setTelegramOk(null)
    try {
      await api.settings.testTelegram("Yad2 Bot is connected! 🏠")
      setTelegramOk(true)
    } catch {
      setTelegramOk(false)
    } finally {
      setTesting(false)
    }
  }

  if (loading) return <div className="p-8 text-muted-foreground">Loading settings...</div>

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Settings</h1>
        <p className="text-muted-foreground text-sm mt-1">Configure your API keys and notification preferences.</p>
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        {/* Bright Data */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Bright Data</CardTitle>
            <CardDescription>
              Used to scrape yad2.co.il via their Web Unlocker (anti-bot bypass).{" "}
              <a href="https://brightdata.com" target="_blank" rel="noreferrer" className="text-primary hover:underline inline-flex items-center gap-0.5">
                brightdata.com <ExternalLink className="h-3 w-3" />
              </a>
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-1">
              <Label>API Token</Label>
              <Input
                type="password"
                placeholder="Your Bright Data API token"
                value={form.brightdata_api_token}
                onChange={(e) => set("brightdata_api_token", e.target.value)}
                autoComplete="off"
              />
            </div>
            <div className="space-y-1">
              <Label>Web Unlocker Zone Name</Label>
              <Input
                placeholder="e.g. unlocker"
                value={form.brightdata_web_unlocker_zone}
                onChange={(e) => set("brightdata_web_unlocker_zone", e.target.value)}
              />
              <p className="text-xs text-muted-foreground">
                Found in your Bright Data dashboard under Proxies & Scraping → Web Unlocker.
              </p>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleTestBrightData}
              disabled={testingBD}
              className="flex items-center gap-2"
            >
              <Wifi className="h-3.5 w-3.5" />
              {testingBD ? "Testing connection..." : "Test Bright Data connection"}
              <StatusDot ok={brightdataOk} />
            </Button>
            {brightdataOk === false && (
              <p className="text-xs text-destructive">
                Connection failed: {brightdataInfo || "Check your API token and zone name."}
              </p>
            )}
            {brightdataOk === true && (
              <p className="text-xs text-green-600">
                Connected! Proxy response received.
                {brightdataInfo && (
                  <span className="block mt-1 font-mono text-muted-foreground break-all">{brightdataInfo}</span>
                )}
              </p>
            )}
          </CardContent>
        </Card>

        {/* Telegram */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Telegram</CardTitle>
            <CardDescription>
              Receive apartment alerts on your phone via Telegram.{" "}
              <a href="https://t.me/BotFather" target="_blank" rel="noreferrer" className="text-primary hover:underline inline-flex items-center gap-0.5">
                Create a bot via @BotFather <ExternalLink className="h-3 w-3" />
              </a>
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-1">
              <Label>Bot Token</Label>
              <Input
                type="password"
                placeholder="1234567890:ABCdefGHIjklMNOpqrsTUVwxyz"
                value={form.telegram_bot_token}
                onChange={(e) => set("telegram_bot_token", e.target.value)}
                autoComplete="off"
              />
            </div>
            <div className="space-y-1">
              <Label>Chat ID</Label>
              <Input
                placeholder="Your Telegram chat ID (e.g. 123456789)"
                value={form.telegram_chat_id}
                onChange={(e) => set("telegram_chat_id", e.target.value)}
              />
              <p className="text-xs text-muted-foreground">
                Send any message to your bot, then visit{" "}
                <code className="bg-muted px-1 rounded">https://api.telegram.org/bot&lt;TOKEN&gt;/getUpdates</code>{" "}
                to find your chat ID.
              </p>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleTestTelegram}
              disabled={testing}
              className="flex items-center gap-2"
            >
              <Send className="h-3.5 w-3.5" />
              {testing ? "Sending..." : "Send test message"}
              <StatusDot ok={telegramOk} />
            </Button>
            {telegramOk === false && (
              <p className="text-xs text-destructive">Test failed. Check your bot token and chat ID, and make sure you've started the bot.</p>
            )}
            {telegramOk === true && (
              <p className="text-xs text-green-600">Success! Check your Telegram.</p>
            )}
          </CardContent>
        </Card>

        {error && <p className="text-sm text-destructive">{error}</p>}

        <Button type="submit" disabled={saving} className="flex items-center gap-2">
          <Save className="h-4 w-4" />
          {saving ? "Saving..." : saved ? "Saved!" : "Save Settings"}
        </Button>
      </form>
    </div>
  )
}
