{ TCustomDisplay (inc\TDisplay.PAS in the original)

  How the display works, as far as the code of this unit tells:

  The display control has no surfaces of its own. It shows the surfaces of its active display
  controller (FActiveDC), which is one of PrimaryDC and SecondaryDC; SwapDC (also Alt+Enter in
  KeyDown) switches between the two. A controller owns surface 0, the output (the window
  through GDI, or the DirectDraw primary surface), and with double or triple buffering
  (BufferingScheme) back surfaces 1 and 2 that the game draws on. FSurfaceIndex is the back
  surface to show next; with triple buffering UpdateFrame alternates it between 1 and 2.

  Life cycle:
  - Create sets the size to 100 x 100, the color to black, the default options
    [doAutoSwapDC, doAutoStartUpdateFrameLoop, doAutoActivatePrimaryDC, doBltOnWMPAINT],
    double buffering and back surfaces of 640 x 480, and (outside the designer) makes the
    owner the parent and creates the TDDrawFSWinControl that the full screen controllers draw
    in.
  - Loaded creates the window handle; CreateWnd lets the active controller know that the
    window was recreated (WindowRecreated) and, with doAutoActivatePrimaryDC, posts
    WM_DISPLAYC with WParam 2 to activate the primary controller once the window exists.
  - ActivateDC deactivates the active controller and activates the new one. With
    doRestoreSurfacesOnSwap the contents of the old surfaces are captured in TDataSurfaces
    first and remapped into the surfaces of the new controller. When the new controller
    cannot be activated, the old one is activated again and the result is
    DCERR_ACTIVATEFAILED. The frame loop is paused meanwhile; a change of the output size
    calls Resize, a change of the back surface size OnResizeBackSurface, then OnActivateDC
    follows and, with doAutoStartUpdateFrameLoop, the frame loop starts.
  - DeactivateDC calls OnDeactivateDC and deactivates the active controller.
  - Destroy stops the frame loop, deactivates the controller and frees the full screen window
    unless it is already being destroyed.

  The frame loop:
  - StartUpdateFrameLoop runs UpdateFrame at FrameRate frames per second. In umAsynchrone mode
    a TUpdateFrameThread waits for the frame time (FFrameTime, 1000 / FrameRate ms, 2 ms less
    for the thread) and calls UpdateFrame in the main thread through Synchronize; in
    umSynchrone mode StartUpdateFrameLoop itself loops, calling UpdateFrame and
    Application.ProcessMessages, until the loop is stopped or the application terminates.
  - PauseFrameUpdateLoop and ResumeFrameUpdateLoop nest (FPauseCount) and suspend and resume
    the thread; StopUpdateFrameLoop resumes the thread as often as needed and terminates it.
  - UpdateFrame switches the triple buffer, sends a MouseMove(-1, -1) when the mouse left the
    output with no button down, calls OnUpdateFrame (the game draws the frame on the back
    surface it gets; an exception there only shows a message), counts the frame for the frame
    rate (NewFrame), waits for the frame time or the vertical blank (WaitForVerticalBlank) and
    shows the back surface (ExecuteBltSurfaceEvent).
  - ExecuteBltSurfaceEvent calls OnBltSurface and then, depending on BackSurfaceControlMode:
    bmBltSurface blits the whole back surface to the output (BltSurface),
    bmBltInvalidatedSurface blits only the blocks marked in the controller's invalidation
    matrix (BltInvalidatedSurface; Invalidate and InvalidateAll mark them), bmPageFlipping
    flips (FlipSurface; controllers that cannot flip blit and return DCERR_NOFLIP) and bmNone
    shows nothing. With doShowFrameRate the controller writes the frame rate on the output.

  The options (Options):
  - doAutoResizeBackSurface: the back surfaces follow the size of the output (Resize and the
    controllers' Activate).
  - doAutoSwapDC: not tested in this unit.
  - doAutoStartUpdateFrameLoop: ActivateDC and SetUpdateFrameMode start the frame loop.
  - doAutoActivatePrimaryDC: CreateWnd activates the primary controller.
  - doShowFrameRate: ExecuteBltSurfaceEvent shows the frame rate.
  - doShowErrors: ShowError shows a message box.
  - doFocusAble: a mouse click focuses the output window.
  - doRestoreSurfacesOnSwap: ActivateDC copies the surface contents to the new controller.
  - doBltOnWMPAINT: WM_PAINT invalidates everything and shows the back surface again.
  - doAutoEnableDDraw: TWindows16DC activates DirectDraw to find the best 16 bit format.

  The status (FStatus): dsFrameLoopActive and dsFrameLoopPaused belong to the frame loop;
  dsDDrawEnabled, dsDirectInputEnabled, dsAsynchrone and dsExclusiveAccess are not used here.

  The events:
  - OnBltSurface(Sender): before the back surface is shown.
  - OnUpdateFrame(Sender, DC, SurfaceType): draw the frame on back surface SurfaceType of DC.
  - OnSurfaceDataLost(DC, SurfaceType): the contents of a surface were lost (a DirectDraw
    surface was restored, or the back surfaces were resized) and must be drawn again.
  - OnResize(Sender): the output changed its size.
  - OnError(ErrorStr, Error): declared and published, not called in this unit.
  - OnActivateDC, OnDeactivateDC(Sender, DC): a controller was activated or is deactivated.
  - OnHide, OnShow(Sender): the output is hidden or shown (Hide and Show; the full screen
    controllers hide when the application is deactivated and show again through WM_DISPLAYC
    with WParam 1).
  - OnResizeBackSurface(DC, Width, Height): the back surfaces got a new size.
  - OnSwapDC(DC): SwapDC is about to activate DC.

  The messages: WM_SIZE calls Resize; WM_PAINT is handled as described for doBltOnWMPAINT;
  the windowed controllers see the window messages first (TAbstractDC.WndProc) and swallow
  WM_NCPAINT and WM_ERASEBKGND; CM_WANTSPECIALKEY and CN_KEYUP keep the arrow keys for the
  display; WM_DISPLAYC carries the posted requests.

  The controllers (Register puts them on the GFX Engine page of the component palette;
  TDDrawFullScr08DC and the TDDrawWnd DCs have bitmaps in the package but no code):
  - TWindowsDC and its descendants draw in the display's window through GDI: TWindows08DC
    with 8 bit DIBs and a logical palette, TWindows16DC with 16 bit DIB sections (555 or 565,
    PixelFormat), TWindows24DC and TWindows32DC with 24 and 32 bit ones. Every block of the
    invalidation matrix is blitted on its own (GetInvBlockSize).
  - TDDrawFullScrDC and its descendants switch the screen to DisplayWidth x DisplayHeight at
    16, 24 or 32 bits and draw in the full screen window through DirectDraw: a flipping chain
    in video memory when the back surfaces have the size of the screen (UseVideoMemory), else
    separate back surfaces that are blitted. They hide the application's forms while they
    are active, hook the main window for WM_ACTIVATEAPP and WM_DISPLAYCHANGE, and restore
    lost surfaces (VerifyLostSurfaces). UseVerticalBlank waits for the vertical blank;
    DebugMode leaves the window where it is; Enable3D asks for 3D capable surfaces.

  The error codes: DCERR_NOTSUPPORTED (not supported by the controller), DCERR_ACTIVATEFAILED,
  DCERR_FAILED (no invalidation matrix, or an exception during activation), DCERR_ACTIVATED
  (already activated), DCERR_NOTACTIVATED and DCERR_NOFLIP (blitted instead of flipped).

  The controller interface (TAbstractDC), in the order of its VMT:
  - GetInvMatrix, InitInvMatrix, Invalidate, InvalidateAll: the invalidation matrix (blocks
    of the back surface that changed; TMatrix values count down once per shown frame).
  - SetPrimarySurfaceRgn, GetPrimarySurfaceRgn: the rectangle of the output that shows the
    back surface.
  - GetStatus (dsVisible, dsActivated, dsWindowed); GetDisplay, OutputWnd and Handle: the
    display, the control and the window drawn in.
  - GetPalette, GetHPalette, SetPalet, RealizePaletNow: the palette of 8 bit controllers.
  - GetSurface, GetSurfaceCount: surface 0 (the output) and the back surfaces.
  - WndProc: the window messages of the windowed controllers (False swallows a message).
  - SupportDisplayMode: whether the controller can work with the display (SupportDC).
  - WindowRecreated: the window handle changed.
  - ShowError passes an error message to the display; Hide and Show hide and show the output.
  - GetPixPosofBlock, GetBlockPosofPix, GetInvBlockSize: block and pixel coordinates of the
    invalidation matrix.
  - NewFrame, ShowFrameRate: the frame rate; Activate, Deactivate: start and stop working.
  - FlipSurface, BltSurface, BltInvalidatedSurface: show a back surface.
  - ResizeBackSurfaces: gives the back surfaces a new size.
  - GetMousePos: the mouse position in output coordinates (-1, -1 outside).
  - WaitForVerticalBlank: waits for the frame time or the vertical blank.

  This comment also keeps the Assert in CreateWnd on the line that the original reports
  (1350, counted through the include file). }

function TCustomDisplay.GetPalette: HPALETTE;
begin
  if not (csDesigning in ComponentState) then
  begin
    Result := 0;
    if FActiveDC <> nil then
      Result := FActiveDC.GetHPalette;
    if Result = 0 then
      Result := inherited GetPalette;
  end
  else
    Result := inherited GetPalette;
end;

procedure TCustomDisplay.CreateParams(var Params: TCreateParams);
begin
  inherited CreateParams(Params);
  if not (csDesigning in ComponentState) then
    Params.WindowClass.style := Params.WindowClass.style or CS_OWNDC;
end;

procedure TCustomDisplay.CreateWnd;
begin
  Assert(not (csDestroying in ComponentState));
  inherited CreateWnd;
  if not (csDesigning in ComponentState) then
  begin
    if FActiveDC <> nil then
      FActiveDC.WindowRecreated;
    if (FPrimaryDC <> nil) and (FActiveDC = nil) and (doAutoActivatePrimaryDC in FOptions) then
      PostMessage(Handle, WM_DISPLAYC, 2, 0);
  end;
end;

procedure TCustomDisplay.SetFrameRate(Value: Integer);
begin
  FFrameRate := Value;
  if FFrameRate <> 0 then
    FFrameTime := Round(1000 / FFrameRate)
  else
    FFrameTime := 0;
end;

procedure TCustomDisplay.SetCursor(Value: TCursor);
begin
  TControl(Self).Cursor := Value;
  if FFSWinControl <> nil then
    FFSWinControl.Cursor := Value;
end;

function TCustomDisplay.GetCursor: TCursor;
begin
  Result := TControl(Self).Cursor;
end;

procedure TCustomDisplay.MouseDown(Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
begin
  if (doFocusAble in FOptions) and (FActiveDC <> nil) then
    Windows.SetFocus(FActiveDC.Handle);
  if Assigned(OnMouseDown) then
    OnMouseDown(Self, Button, Shift, X, Y);
end;

procedure TCustomDisplay.KeyDown(var Key: Word; Shift: TShiftState);
begin
  inherited KeyDown(Key, Shift);
  if (Key = VK_RETURN) and (Shift = [ssAlt]) then
    SwapDC;
end;

procedure TCustomDisplay.SetBufferingScheme(Value: TBufferingScheme);
begin
  if FActiveDC = nil then
    FBufferingScheme := Value
  else
    ShowError('Cannot change buffering scheme when DC is activated');
  case FBufferingScheme of
    bsSingle: FSurfaceIndex := 0;
    bsDouble: FSurfaceIndex := 1;
    bsTripple: FSurfaceIndex := 2;
  end;
end;

procedure TCustomDisplay.SetUpdateFrameMode(Value: TUpdateFrameMode);
begin
  if not (dsFrameLoopActive in FStatus) then
  begin
    FUpdateFrameMode := Value;
    if not (csDesigning in ComponentState) and (doAutoStartUpdateFrameLoop in FOptions) and
      not (csLoading in ComponentState) then
      StartUpdateFrameLoop;
  end
  else
    ShowError('Cannot change update frame loop mode when UpdateFrame loop is activated');
end;

constructor TCustomDisplay.Create(AOwner: TComponent);
begin
  inherited Create(AOwner);
  Width := 100;
  Height := 100;
  Color := clBlack;
  FOptions := [doAutoSwapDC, doAutoStartUpdateFrameLoop, doAutoActivatePrimaryDC, doBltOnWMPAINT];
  FBackSurfaceControlMode := bmBltSurface;
  FBackSurfaceWidth := 640;
  FBackSurfaceHeight := 480;
  FBufferingScheme := bsDouble;
  FUpdateFrameMode := umAsynchrone;
  if not (csDesigning in ComponentState) then
  begin
    Parent := TWinControl(AOwner);
    FFSWinControl := TDDrawFSWinControl.Create(Application);
    FFSWinControl.FDisplay := Self;
  end;
end;

destructor TCustomDisplay.Destroy;
begin
  if not (csDesigning in ComponentState) then
  begin
    StopUpdateFrameLoop;
    if FActiveDC <> nil then
    begin
      FActiveDC.Deactivate;
      FActiveDC := nil;
    end;
    if (FFSWinControl <> nil) and not (csDestroying in FFSWinControl.ComponentState) then
    begin
      FFSWinControl.Destroy;
      FFSWinControl := nil;
    end;
  end;
  inherited Destroy;
end;

procedure TCustomDisplay.Loaded;
begin
  inherited Loaded;
  if not (csDesigning in ComponentState) then
    HandleNeeded;
end;

procedure TCustomDisplay.GetMousePos(var X, Y: Integer);
begin
  if FActiveDC <> nil then
    FActiveDC.GetMousePos(X, Y);
end;

function TCustomDisplay.GetMouseButton: Integer;
begin
  Result := 0;
  if GetAsyncKeyState(VK_LBUTTON) and $8000 <> 0 then
    Result := Result or 1;
  if GetAsyncKeyState(VK_RBUTTON) and $8000 <> 0 then
    Result := Result or 2;
  if GetAsyncKeyState(VK_MBUTTON) and $8000 <> 0 then
    Result := Result or 4;
end;

procedure TCustomDisplay.SurfaceDataLost(SurfaceType: Integer);
begin
  if Assigned(FOnSurfaceDataLost) then
    FOnSurfaceDataLost(FActiveDC, SurfaceType);
end;

procedure TCustomDisplay.ResizeBackSurfaces(AWidth, AHeight: Integer);
var
  I: Integer;
begin
  FBackSurfaceWidth := AWidth;
  FBackSurfaceHeight := AHeight;
  if not (csDesigning in ComponentState) and (FActiveDC <> nil) and (FBufferingScheme <> bsSingle) then
    if (FActiveDC.GetSurface(1).Width <> AWidth) or (FActiveDC.GetSurface(1).Height <> AHeight) then
    begin
      FActiveDC.ResizeBackSurfaces(FBackSurfaceWidth, FBackSurfaceHeight);
      for I := 1 to Ord(FBufferingScheme) do
        SurfaceDataLost(I);
    end;
  if Assigned(FOnResizeBackSurface) then
    FOnResizeBackSurface(FActiveDC, AWidth, AHeight);
end;

procedure TCustomDisplay.SetBackSurfaceWidth(Value: Integer);
begin
  if Value >= 0 then
    ResizeBackSurfaces(Value, FBackSurfaceHeight);
end;

procedure TCustomDisplay.SetBackSurfaceHeight(Value: Integer);
begin
  if Value >= 0 then
    ResizeBackSurfaces(FBackSurfaceWidth, Value);
end;

procedure TCustomDisplay.Resize;
begin
  if FActiveDC <> nil then
  begin
    with FActiveDC do
    begin
      GetPrimarySurfaceRgn^.Left := 0;
      GetPrimarySurfaceRgn^.Right := GetSurface(0).Width;
      GetPrimarySurfaceRgn^.Top := 0;
      GetPrimarySurfaceRgn^.Bottom := GetSurface(0).Height;
    end;
    if doAutoResizeBackSurface in FOptions then
      ResizeBackSurfaces(FActiveDC.GetSurface(0).Width, FActiveDC.GetSurface(0).Height);
  end
  else if doAutoResizeBackSurface in FOptions then
    ResizeBackSurfaces(Width, Height);
  if Assigned(FOnResize) then
    FOnResize(Self);
end;

function TCustomDisplay.GetDC(Index: Integer): TAbstractDC;
begin
  case Index of
    -1: Result := FActiveDC;
    0: Result := FPrimaryDC;
    1: Result := FSecondaryDC;
  else
    Result := nil;
  end;
end;

procedure TCustomDisplay.CMWantSpecialKey(var Message: TCMWantSpecialKey);
begin
  inherited;
  if (Message.CharCode = VK_LEFT) or (Message.CharCode = VK_RIGHT) or (Message.CharCode = VK_UP) or
    (Message.CharCode = VK_DOWN) then
    Message.Result := 1;
end;

procedure TCustomDisplay.CMKeyUP(var Message: TWMKeyUp);
begin
  inherited;
  if (Message.CharCode = VK_LEFT) or (Message.CharCode = VK_RIGHT) or (Message.CharCode = VK_UP) or
    (Message.CharCode = VK_DOWN) then
    Message.Result := 0;
end;

function TCustomDisplay.GetMouseAboveSurface: Boolean;
var
  P: TPoint;
  R: TRect;
begin
  if FActiveDC <> nil then
  begin
    if dsWindowed in FActiveDC.GetStatus then
    begin
      GetWindowRect(Handle, R);
      GetCursorPos(P);
      Result := (P.X >= R.Left) and (P.X < R.Right) and (P.Y >= R.Top) and (P.Y < R.Bottom);
    end
    else
      Result := True;
  end
  else
    Result := False;
end;

procedure TCustomDisplay.WndProc(var Message: TMessage);
begin
  if not (csDesigning in ComponentState) then
  begin
    if (FActiveDC <> nil) and (dsWindowed in FActiveDC.GetStatus) then
    begin
      if FActiveDC.WndProc(Message) then
        inherited WndProc(Message);
      if Message.Msg = WM_PAINT then
      begin
        FActiveDC.InvalidateAll;
        if doBltOnWMPAINT in FOptions then
          ExecuteBltSurfaceEvent;
      end;
    end
    else
      inherited WndProc(Message);
    if Message.Msg = WM_SIZE then
      Resize;
    if (Message.Msg = WM_DISPLAYC) and not (csDestroying in ComponentState) then
    begin
      case Message.WParam of
        1: Show;
        2:
          try
            ActivateDC(FPrimaryDC);
          except
          end;
      end;
      Message.Result := 0;
    end;
  end
  else
    inherited WndProc(Message);
end;

procedure TCustomDisplay.ShowError(Msg: string);
begin
  if doShowErrors in FOptions then
    MessageDlg(Msg, mtError, [mbOK], 0);
end;

function TCustomDisplay.ExecuteBltSurfaceEvent: HResult;
begin
  try
    Result := 0;
    if (FActiveDC <> nil) and (dsVisible in FActiveDC.GetStatus) then
    begin
      if Assigned(FOnBltSurface) then
        FOnBltSurface(Self);
      if FBufferingScheme <> bsSingle then
        case FBackSurfaceControlMode of
          bmPageFlipping: Result := FActiveDC.FlipSurface(FSurfaceIndex);
          bmBltSurface: Result := FActiveDC.BltSurface(FSurfaceIndex);
          bmBltInvalidatedSurface: Result := FActiveDC.BltInvalidatedSurface(FSurfaceIndex);
        end;
      if doShowFrameRate in FOptions then
        FActiveDC.ShowFrameRate;
    end;
  except
    ShowMessage('Exception occured during ExecuteBltSurface event');
    raise;
  end;
end;

procedure TCustomDisplay.Hide;
begin
  if Assigned(FOnHide) then
    FOnHide(Self);
  if (FActiveDC <> nil) and not (csDesigning in ComponentState) then
    FActiveDC.Hide;
end;

procedure TCustomDisplay.Show;
begin
  if (FActiveDC <> nil) and not (csDesigning in ComponentState) then
    FActiveDC.Show;
  if Assigned(FOnShow) then
    FOnShow(Self);
end;

function TCustomDisplay.SupportDC(DC: TAbstractDC): HResult;
begin
  if DC <> nil then
    Result := DC.SupportDisplayMode(Self)
  else
    Result := DCERR_NOTSUPPORTED;
end;

{ Deactivates the active DC and activates DC; falls back to the old DC when that fails. With
  doRestoreSurfacesOnSwap the contents of the surfaces are copied over to the new DC. }
function TCustomDisplay.ActivateDC(DC: TAbstractDC): HResult;
var
  OldBackW, OldBackH, OldW, OldH: Integer;
  OldDC: TAbstractDC;
  I: Integer;
  Surfaces: array[0..2] of TDataSurface;
begin
  if (FActiveDC <> DC) and not (dsActivated in DC.GetStatus) then
  begin
    OldW := 0;
    OldH := 0;
    OldBackW := FBackSurfaceWidth;
    OldBackH := FBackSurfaceHeight;
    PauseFrameUpdateLoop;
    FSurfaceIndex := 1;
    OldDC := nil;
    FillChar(Surfaces, SizeOf(Surfaces), 0);
    if FActiveDC <> nil then
    begin
      OldW := FActiveDC.GetSurface(0).Width;
      OldH := FActiveDC.GetSurface(0).Height;
      OldDC := FActiveDC;
      if doRestoreSurfacesOnSwap in FOptions then
        for I := 0 to Ord(FBufferingScheme) do
        begin
          Surfaces[I] := TDataSurface.Create(0, 0, 0, nil);
          if Surfaces[I].CaptureSurface(FActiveDC.GetSurface(I), nil) < 0 then
          begin
            Surfaces[I].Free;
            Surfaces[I] := nil;
          end;
        end;
      DeactivateDC;
      FActiveDC := nil;
    end;
    Result := DC.Activate(Self);
    if Result >= 0 then
      FActiveDC := DC
    else
    begin
      ShowError('Could not activate Display Control ' + DC.ClassName + ' (Error:' + IntToStr(Result) + ')');
      if (OldDC <> nil) and (OldDC.Activate(Self) >= 0) then
        FActiveDC := OldDC;
      Result := DCERR_ACTIVATEFAILED;
    end;
    ResumeFrameUpdateLoop;
    if FActiveDC <> nil then
    begin
      if doRestoreSurfacesOnSwap in FOptions then
        for I := 0 to Ord(FBufferingScheme) do
          if Surfaces[I] <> nil then
            RemapSurface(Surfaces[I], FActiveDC.GetSurface(I));
      Windows.SetFocus(FActiveDC.Handle);
    end;
    for I := 0 to Ord(FBufferingScheme) do
      if Surfaces[I] <> nil then
        Surfaces[I].Free;
    if (OldDC <> nil) and (FActiveDC <> nil) and
      ((FActiveDC.GetSurface(0).Width <> OldW) or (FActiveDC.GetSurface(0).Height <> OldH)) then
      Resize;
    if (FActiveDC <> nil) and Assigned(FOnResizeBackSurface) and (FBufferingScheme <> bsSingle) and
      ((OldBackW <> FBackSurfaceWidth) or (OldBackH <> FBackSurfaceHeight)) then
      FOnResizeBackSurface(FActiveDC, FBackSurfaceWidth, FBackSurfaceHeight);
    if FActiveDC <> nil then
    begin
      if Assigned(FOnActivateDC) then
        FOnActivateDC(Self, FActiveDC);
      if (Result >= 0) and (doAutoStartUpdateFrameLoop in FOptions) and (FActiveDC <> nil) and
        not (dsFrameLoopActive in FStatus) then
        StartUpdateFrameLoop;
    end;
  end
  else
    Result := DCERR_ACTIVATED;
end;

function TCustomDisplay.DeactivateDC: HResult;
begin
  if (FActiveDC <> nil) and (dsActivated in FActiveDC.GetStatus) then
  begin
    if Assigned(FOnDeactivateDC) then
      FOnDeactivateDC(Self, FActiveDC);
    FActiveDC.Deactivate;
    FActiveDC := nil;
  end;
  Result := 0;
end;

function TCustomDisplay.SwapDC: HResult;
var
  NewDC: TAbstractDC;
begin
  if FPrimaryDC = FActiveDC then
    NewDC := FSecondaryDC
  else
    NewDC := FPrimaryDC;
  if Assigned(FOnSwapDC) then
    FOnSwapDC(NewDC);
  if NewDC <> nil then
    Result := ActivateDC(NewDC)
  else
    Result := DCERR_NOTSUPPORTED;
end;

procedure TCustomDisplay.UpdateFrame;
begin
  if FBufferingScheme = bsTripple then
    if FSurfaceIndex = 1 then
      FSurfaceIndex := 2
    else
      FSurfaceIndex := 1;
  if GetMouseAboveSurface <> FMouseAboveSurface then
  begin
    FMouseAboveSurface := not FMouseAboveSurface;
    if not FMouseAboveSurface and (GetMouseButton = 0) then
      MouseMove([], -1, -1);
  end;
  if Assigned(FOnUpdateFrame) then
    try
      FOnUpdateFrame(Self, FActiveDC, FSurfaceIndex);
    except
      ShowMessage('Exception occurred during UpdateFrame event');
    end;
  if FActiveDC <> nil then
  begin
    FActiveDC.NewFrame;
    FActiveDC.WaitForVerticalBlank;
    ExecuteBltSurfaceEvent;
  end;
end;

procedure TCustomDisplay.StopUpdateFrameLoop;
begin
  if dsFrameLoopActive in FStatus then
  begin
    if FUpdateFrameThread <> nil then
    begin
      while FUpdateFrameThread.Suspended do
        FUpdateFrameThread.Resume;
      FUpdateFrameThread.Terminate;
      FUpdateFrameThread := nil;
    end;
    FStatus := FStatus - [dsFrameLoopActive];
  end;
  FPauseCount := 0;
  FStatus := FStatus - [dsFrameLoopPaused];
end;

procedure TCustomDisplay.PauseFrameUpdateLoop;
begin
  Inc(FPauseCount);
  if not (dsFrameLoopPaused in FStatus) then
  begin
    FStatus := FStatus + [dsFrameLoopPaused];
    if FUpdateFrameThread <> nil then
      FUpdateFrameThread.Suspend;
  end;
end;

procedure TCustomDisplay.ResumeFrameUpdateLoop;
begin
  if dsFrameLoopPaused in FStatus then
  begin
    Dec(FPauseCount);
    if FPauseCount = 0 then
    begin
      FStatus := FStatus - [dsFrameLoopPaused];
      if FUpdateFrameThread <> nil then
        FUpdateFrameThread.Resume;
    end;
  end;
end;

{ Starts the frame loop: a TUpdateFrameThread (umAsynchrone), or a loop that runs here until
  the loop is stopped (umSynchrone). }
procedure TCustomDisplay.StartUpdateFrameLoop;
begin
  if not (dsFrameLoopActive in FStatus) then
  begin
    FStatus := FStatus + [dsFrameLoopActive];
    if FUpdateFrameMode = umAsynchrone then
      FUpdateFrameThread := TUpdateFrameThread.Create(Self)
    else
      while dsFrameLoopActive in FStatus do
        if (FActiveDC <> nil) and not Application.Terminated then
        begin
          if not (dsFrameLoopPaused in FStatus) and (FActiveDC <> nil) then
            UpdateFrame;
          Application.ProcessMessages;
        end
        else
          StopUpdateFrameLoop;
  end;
  FPauseCount := 0;
  FStatus := FStatus - [dsFrameLoopPaused];
end;
