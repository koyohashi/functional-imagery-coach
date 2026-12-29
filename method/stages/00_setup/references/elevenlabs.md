# Connecting ElevenLabs

Checked on ElevenLabs' own pages on 26 December 2026. If their page looks different, trust the page.

**Tell them first, in your own words**
- The free plan is $0, with 10,000 credits a month ([pricing](https://elevenlabs.io/pricing)). One recording uses about
  1,700. No card is needed for the free plan. Never suggest they pay.
- The words of their recording go to ElevenLabs, under ElevenLabs' privacy policy. Nothing else from this folder does.
- Free recordings are for personal, non-commercial use. If they ever publish one, they must credit "elevenlabs.io" in the
  title ([rules](https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform)).

**Steps, one per message.** They do these themselves, in their own browser. You never sign up, sign in or see the key.
1. Make a free account at elevenlabs.io.
2. **Make a voice.** A free account can't use the Voice Library from outside the website
   ([source](https://elevenlabs.io/docs/overview/capabilities/voices)), so they design one. Go to Voices, create a new
   voice, choose Voice Design, and paste a description such as:
   *A calm, warm adult narrator. Soft, low and unhurried, close to the microphone. Studio quality.*
   Listen to the three samples and save one. This uses some of the month's credits. (Accounts from before March 2026 may
   still have default voices. ElevenLabs is retiring those, so a designed one is safer.)
3. **Make a key** at elevenlabs.io/app/developers/api-keys. Create a key, keep the restrictions switched on, and allow only:
   Text to Speech (Access), Voices (Read), User (Read). Set the credit limit to 5,000. Copy the key.
   **Not into this chat.**
4. Run `coach.py voice key`. A small window opens on their screen. They paste the key there and press Save. The letters
   stay hidden, and you only see whether it worked.
5. Show the names of the voices it lists. Ask which one. `coach.py voice choose NUMBER`. Then carry on with setup.

If any step gets annoying, use the computer's own voice and carry on. They can come back to this any time.
To remove the key: `coach.py voice forget`, and delete it on the website too.
