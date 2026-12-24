unit SelAbDlg;

{ SelAbDlg, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json. }


{$R+,Q+}

interface
uses
  Classes, Controls, Forms, StdCtrls, ExtCtrls,
  ComCtrls, Engine, AoWE, IvMulti, AoWDlg;

type
  TAbilitySelectionDlg = class;


  { TAbilitySelectionDlg (instance size 536, VMT 00410004; $214 FAbilities) }
  TAbilitySelectionDlg = class(TAoWDialog)
  published
    BottomPnl: TPanel; { +01E0 }
    OKBtn: TButton; { +01E4 }
    CancelBtn: TButton; { +01E8 }
    ClientPnl: TPanel; { +01EC }
    MainPageControl: TPageControl; { +01F0 }
    GeneralSheet: TTabSheet; { +01F4 }
    AddBtn: TButton; { +01F8 }
    DeleteBtn: TButton; { +01FC }
    SelectedAbBox: TListBox; { +0200 }
    AvailableAbBox: TListBox; { +0204 }
    Panel2: TPanel; { +0208 }
    Panel3: TPanel; { +020C }
    Translator: TIvTranslator; { +0210 }
    procedure AddBtnClick(Sender: TObject);
    procedure DeleteBtnClick(Sender: TObject);
    procedure FormShow(Sender: TObject);
    procedure AvailableAbBoxClick(Sender: TObject);
    procedure SelectedAbBoxClick(Sender: TObject);
  public
    FAbilityOwner: TAbilityOwner; { $214, owned working copy }

    constructor CreateSelection(AbilityOwner: TAbilityOwner; AOwner: TComponent);

    procedure UpdateAddButton;
    procedure UpdateDeleteButton;
    destructor Destroy; override;
    procedure UpdateAvailableAbilities; virtual; { +080, available abilities }
    procedure UpdateSelectedAbilities; virtual; { +084, selected abilities }
    function GetSelectedAbilityName(AbilityID: Integer): string; virtual; { +088 }
    function GetAvailableAbilityName(AbilityID: Integer): string; virtual; { +08C }
    function CanDeleteAbility(AbilityID: Integer): Boolean; virtual; { +090 }
    function CanAddAbility(AbilityID: Integer): Boolean; virtual; { +094 }
  end;


implementation

constructor TAbilitySelectionDlg.CreateSelection(AbilityOwner: TAbilityOwner; AOwner: TComponent);
begin
  inherited Create(AOwner);
  FAbilityOwner := TAbilityOwner(AbilityOwner.Copy(AoWEngine));
end;

destructor TAbilitySelectionDlg.Destroy;
begin
  FAbilityOwner.Free;
  inherited Destroy;
end;

procedure TAbilitySelectionDlg.UpdateAvailableAbilities;
var
  I, ItemIndex, TopIndex: Integer;
  List: TStringList;
begin
  List := TStringList.Create;
  ItemIndex := AvailableAbBox.ItemIndex;
  TopIndex := AvailableAbBox.TopIndex;
  for I := 0 to AoWHSSet.FAbilityControl.GetCount - 1 do
    if AoWHSSet.FAbilityControl.GetAbility(I) <> nil then
      if AoWHSSet.FAbilityControl.GetAbility(I).CanExpand(FAbilityOwner) then
        List.AddObject(GetAvailableAbilityName(I), TObject(I));
  AvailableAbBox.Items.Assign(List);
  AvailableAbBox.TopIndex := TopIndex;
  AvailableAbBox.ItemIndex := ItemIndex;
  if AvailableAbBox.ItemIndex < 0 then AvailableAbBox.ItemIndex := 0;
  List.Free;
end;

procedure TAbilitySelectionDlg.UpdateSelectedAbilities;
var
  I, SavedIndex: Integer;
begin
  with SelectedAbBox do
  begin
    SavedIndex := ItemIndex;
    Items.Clear;
  end;
  for I := 0 to FAbilityOwner.GetAbCount - 1 do
    if FAbilityOwner.GetAbSet(I) then
      if FAbilityOwner.GetAbilitySelectionTypes * AoWHSSet.FAbilityControl.GetAbility(I).FSelectionTypes <> [] then
        SelectedAbBox.Items.AddObject(GetSelectedAbilityName(I), TObject(I));
  SelectedAbBox.ItemIndex := SavedIndex;
  if SelectedAbBox.ItemIndex < 0 then
    SelectedAbBox.ItemIndex := SelectedAbBox.Items.Count - 1;
end;

function TAbilitySelectionDlg.GetSelectedAbilityName(AbilityID: Integer): string;
begin
  Result := AoWHSSet.FAbilityControl.GetAbility(AbilityID).GetName(FAbilityOwner);
end;

function TAbilitySelectionDlg.GetAvailableAbilityName(AbilityID: Integer): string;
begin
  Result := AoWHSSet.FAbilityControl.GetAbility(AbilityID).ExpandName(FAbilityOwner);
end;

function TAbilitySelectionDlg.CanDeleteAbility(AbilityID: Integer): Boolean;
begin
  Result := True;
end;

function TAbilitySelectionDlg.CanAddAbility(AbilityID: Integer): Boolean;
begin
  Result := AoWHSSet.FAbilityControl.GetAbility(AbilityID).CanExpand(FAbilityOwner);
end;

procedure TAbilitySelectionDlg.UpdateAddButton;
var
  Index: Integer;
begin
  with AvailableAbBox do
    if ItemIndex <> -1 then
    begin
      Index := Integer(Items.Objects[ItemIndex]);
      AddBtn.Enabled := CanAddAbility(Index);
    end
    else AddBtn.Enabled := False;
end;

procedure TAbilitySelectionDlg.UpdateDeleteButton;
var
  Index: Integer;
begin
  with SelectedAbBox do
    if ItemIndex <> -1 then
    begin
      Index := Integer(Items.Objects[ItemIndex]);
      DeleteBtn.Enabled := CanDeleteAbility(Index);
    end
    else DeleteBtn.Enabled := False;
end;

procedure TAbilitySelectionDlg.AddBtnClick(Sender: TObject);
begin
  FAbilityOwner.ExpandAbility(Integer(AvailableAbBox.Items.Objects[AvailableAbBox.ItemIndex]));
  UpdateSelectedAbilities;
  UpdateAvailableAbilities;
  UpdateAddButton;
  UpdateDeleteButton;
end;

procedure TAbilitySelectionDlg.DeleteBtnClick(Sender: TObject);
begin
  FAbilityOwner.RemoveAbility(Integer(SelectedAbBox.Items.Objects[SelectedAbBox.ItemIndex]));
  UpdateSelectedAbilities;
  UpdateAvailableAbilities;
  UpdateAddButton;
  UpdateDeleteButton;
end;

procedure TAbilitySelectionDlg.FormShow(Sender: TObject);
begin
  inherited FormShow(Sender);
  UpdateAvailableAbilities;
  UpdateSelectedAbilities;
  UpdateAddButton;
  UpdateDeleteButton;
end;

procedure TAbilitySelectionDlg.AvailableAbBoxClick(Sender: TObject);
begin
  UpdateAddButton;
end;

procedure TAbilitySelectionDlg.SelectedAbBoxClick(Sender: TObject);
begin
  UpdateDeleteButton;
end;



end.
