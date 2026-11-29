window.TimerRenderer = {
    timerState: null,
    settings: null,
    serverOffset: 0,
    animationFrameId: null,
    soundEnabled: true,
    soundPlayed: false,

    init: function() {
        this.clockEl = document.getElementById('timer-clock');
        this.statusEl = document.getElementById('timer-status');
        this.sessionEl = document.getElementById('session-counter');
        this.modeBadge = document.getElementById('timer-mode-badge');
        this.progressRing = document.getElementById('timer-progress-ring');
        this.toggleBtn = document.getElementById('btn-timer-toggle');
        this.toggleText = document.getElementById('toggle-text');
        this.playIcon = document.getElementById('toggle-icon-play');
        this.pauseIcon = document.getElementById('toggle-icon-pause');
        
        this.trackerCompletedSessionsEl = document.getElementById('tracker-completed-sessions');
        this.trackerCycleProgressEl = document.getElementById('tracker-cycle-progress');
        this.trackerTotalTimeEl = document.getElementById('tracker-total-time');
        this.trackerCompletedCyclesEl = document.getElementById('tracker-completed-cycles');
        this.trackerCycleBadgeEl = document.getElementById('tracker-cycle-badge');

        this.circumference = 2 * Math.PI * 120; // 753.98
        if (this.progressRing) {
            this.progressRing.style.strokeDasharray = `${this.circumference} ${this.circumference}`;
        }
    },

    formatTotalFocusTime: function(totalSeconds) {
        if (!totalSeconds || totalSeconds <= 0) return '0m';
        const totalMinutes = Math.floor(totalSeconds / 60);
        const hours = Math.floor(totalMinutes / 60);
        const mins = totalMinutes % 60;
        
        if (hours > 0) {
            return `${hours}h ${mins}m`;
        }
        return `${mins}m`;
    },

    updateSettings: function(settings) {
        if (!settings) return;
        this.settings = settings;
        this.render();
    },

    updateState: function(state, soundEnabled = true) {
        this.soundEnabled = soundEnabled;
        if (!state) return;

        // Calculate server time offset
        if (state.server_time) {
            this.serverOffset = (state.server_time * 1000) - Date.now();
        }

        const isNewModeOrStatus = !this.timerState || 
            this.timerState.mode !== state.mode || 
            this.timerState.status !== state.status;

        this.timerState = state;
        if (isNewModeOrStatus) {
            this.soundPlayed = false;
        }

        this.render();
        this.startLoop();
    },

    startLoop: function() {
        if (this.animationFrameId) {
            cancelAnimationFrame(this.animationFrameId);
        }

        const loop = () => {
            this.render();
            if (this.timerState && this.timerState.status === 'RUNNING') {
                this.animationFrameId = requestAnimationFrame(loop);
            }
        };

        if (this.timerState && this.timerState.status === 'RUNNING') {
            this.animationFrameId = requestAnimationFrame(loop);
        }
    },

    calculateRemaining: function() {
        if (!this.timerState) return 0;
        
        if (this.timerState.status === 'RUNNING' && this.timerState.target_end_time) {
            const currentServerTimeSec = (Date.now() + this.serverOffset) / 1000;
            const remaining = Math.ceil(this.timerState.target_end_time - currentServerTimeSec);
            return Math.max(0, remaining);
        }

        return Math.max(0, Math.ceil(this.timerState.remaining_seconds || 0));
    },

    render: function() {
        if (!this.timerState) return;

        const remaining = this.calculateRemaining();
        const duration = this.timerState.duration || 1500;

        // Check completion trigger
        if (remaining <= 0 && this.timerState.status === 'RUNNING' && !this.soundPlayed) {
            this.soundPlayed = true;
            const sessionCode = document.querySelector('.session-container')?.dataset.sessionCode;
            if (sessionCode && window.SocketClient) {
                window.SocketClient.emit('timer_complete', {
                    session_code: sessionCode,
                    mode: this.timerState.mode,
                    target_end_time: this.timerState.target_end_time
                });
            }
        }

        // Format MM:SS
        const mins = Math.floor(remaining / 60);
        const secs = remaining % 60;
        const formattedTime = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
        
        if (this.clockEl) this.clockEl.textContent = formattedTime;
        document.title = `${formattedTime} - ${this.timerState.mode.replace('_', ' ')} | FocusSync`;

        // Toggle distraction-free running mode when timer is active
        const sessionContainer = document.querySelector('.session-container');
        if (sessionContainer) {
            sessionContainer.classList.toggle('timer-running-zen', this.timerState.status === 'RUNNING');
        }

        // Update Mode Badge
        if (this.modeBadge) {
            const modeText = this.timerState.mode.replace('_', ' ');
            this.modeBadge.textContent = modeText;
            this.modeBadge.dataset.mode = this.timerState.mode;
        }

        // Update Status Badge
        if (this.statusEl) {
            this.statusEl.textContent = this.timerState.status;
            this.statusEl.className = `timer-status-badge badge rounded-pill px-3 py-1 mt-2 bg-input border-custom ${
                this.timerState.status === 'RUNNING' ? 'text-success' : 'text-secondary-custom'
            }`;
        }

        // Update Cycle Session Counter
        if (this.sessionEl) {
            const interval = this.settings?.long_break_interval || 4;
            const completed = this.timerState.completed_sessions || 0;
            
            if (this.timerState.mode === 'FOCUS') {
                const currentFocusInCycle = (completed % interval) + 1;
                this.sessionEl.textContent = `Focus Session ${currentFocusInCycle} of ${interval}`;
            } else if (this.timerState.mode === 'SHORT_BREAK') {
                const completedFocusInCycle = completed % interval || interval;
                this.sessionEl.textContent = `Short Break (Focus ${completedFocusInCycle} of ${interval} completed)`;
            } else if (this.timerState.mode === 'LONG_BREAK') {
                this.sessionEl.textContent = `Long Break (${interval} Focus Sessions completed)`;
            }
        }

        // Update Progress Ring
        if (this.progressRing) {
            const progressRatio = Math.min(1, Math.max(0, remaining / duration));
            const offset = this.circumference * (1 - progressRatio);
            this.progressRing.style.strokeDashoffset = offset;

            // Class modes
            const modeClass = this.timerState.mode === 'FOCUS' ? 'focus-mode' :
                             (this.timerState.mode === 'SHORT_BREAK' ? 'short-break-mode' : 'long-break-mode');
            this.progressRing.className.baseVal = `timer-circle-progress ${modeClass}`;
        }

        // Update Toggle Play/Pause Button State
        if (this.toggleBtn && this.toggleText && this.playIcon && this.pauseIcon) {
            if (this.timerState.status === 'RUNNING') {
                this.toggleText.textContent = 'Pause';
                this.playIcon.classList.add('d-none');
                this.pauseIcon.classList.remove('d-none');
            } else {
                this.toggleText.textContent = this.timerState.status === 'PAUSED' ? 'Resume' : 'Start';
                this.playIcon.classList.remove('d-none');
                this.pauseIcon.classList.add('d-none');
            }
        }

        // Update Focus Progress Card Metrics
        const totalSessions = this.timerState.total_focus_sessions || 0;
        const totalCycles = this.timerState.total_completed_cycles || 0;
        const totalTimeSecs = this.timerState.total_focus_time_seconds || 0;
        const completedInCycle = this.timerState.completed_sessions || 0;
        const interval = this.settings?.long_break_interval || 4;

        if (this.trackerCompletedSessionsEl) {
            this.trackerCompletedSessionsEl.textContent = totalSessions;
        }
        if (this.trackerCycleProgressEl) {
            this.trackerCycleProgressEl.textContent = `${completedInCycle} / ${interval}`;
        }
        if (this.trackerTotalTimeEl) {
            this.trackerTotalTimeEl.textContent = this.formatTotalFocusTime(totalTimeSecs);
        }
        if (this.trackerCompletedCyclesEl) {
            this.trackerCompletedCyclesEl.textContent = totalCycles;
        }
        if (this.trackerCycleBadgeEl) {
            this.trackerCycleBadgeEl.textContent = `Cycle ${totalCycles + 1}`;
        }
    }
};
